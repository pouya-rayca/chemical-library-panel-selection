// Command science finds a capacity-constrained panel maximizing the
// similarity of the worst-represented member of a finite library.
package main

import (
	"encoding/json"
	"flag"
	"fmt"
	"math"
	"math/bits"
	"os"
	"sort"
)

type Library struct {
	Sim      [][]float64    `json:"similarity"`
	Groups   []string       `json:"groups"`
	Caps     map[string]int `json:"limits"`
	Required []int          `json:"required"`
	K        int            `json:"size"`
}

type Solution struct {
	Selected       []int     `json:"selected"`
	Similarity     []float64 `json:"best_similarity"`
	Representative []int     `json:"representative"`
	Floor          float64   `json:"guaranteed_floor"`
	UpperBound     float64   `json:"upper_bound"`
	Exact          bool      `json:"certified_optimal"`
	Visited        int       `json:"search_nodes"`
}

func (l Library) validate() error {
	n := len(l.Sim)
	if n < 1 || n > 64 || len(l.Groups) != n || l.K < 1 || l.K > n || len(l.Required) > l.K {
		return fmt.Errorf("require 1 to 64 rows, aligned groups and a valid panel size")
	}
	for i, row := range l.Sim {
		if len(row) != n || row[i] != 1 || l.Groups[i] == "" {
			return fmt.Errorf("invalid row %d", i)
		}
		for j, x := range row {
			if math.IsNaN(x) || x < 0 || x > 1 || (j < i && l.Sim[j][i] != x) {
				return fmt.Errorf("similarity must be symmetric and in [0,1]")
			}
		}
	}
	counts := map[string]int{}
	for _, g := range l.Groups {
		counts[g]++
	}
	room := n
	for g, cap := range l.Caps {
		if counts[g] == 0 || cap < 0 {
			return fmt.Errorf("invalid group limit %s", g)
		}
		room -= max(0, counts[g]-cap)
	}
	if room < l.K {
		return fmt.Errorf("insufficient total capacity")
	}
	used := map[string]int{}
	var mask uint64
	for _, i := range l.Required {
		if i < 0 || i >= n || mask&(1<<i) != 0 {
			return fmt.Errorf("invalid required index %d", i)
		}
		mask |= 1 << i
		g := l.Groups[i]
		used[g]++
		if cap, ok := l.Caps[g]; ok && used[g] > cap {
			return fmt.Errorf("mandatory panel exceeds cap for %s", g)
		}
	}
	return nil
}

type search struct {
	library   Library
	all       uint64
	cover     []uint64
	groups    []uint64
	limits    []int
	remaining *int
}

func makeSearch(l Library, floor float64, budget *int) search {
	n := len(l.Groups)
	s := search{library: l, all: (uint64(1) << n) - 1, remaining: budget}
	for i, g := range l.Groups {
		var mask, set uint64
		for j, h := range l.Groups {
			if l.Sim[i][j] >= floor {
				mask |= 1 << j
			}
			if g == h {
				set |= 1 << j
			}
		}
		limit, ok := l.Caps[g]
		if !ok {
			limit = n
		}
		s.cover = append(s.cover, mask)
		s.groups = append(s.groups, set)
		s.limits = append(s.limits, limit)
	}
	return s
}

func (s search) available(selected uint64) uint64 {
	candidates := s.all &^ selected
	for i, group := range s.groups {
		if bits.OnesCount64(selected&group) >= s.limits[i] {
			candidates &^= group
		}
	}
	return candidates
}

// At a fixed similarity floor, every uncovered molecule must be covered by
// at least one of its eligible neighbors. Branch on the rarest obligation.
func (s search) solve(selected, covered, excluded uint64) (uint64, bool) {
	if *s.remaining == 0 {
		return 0, false
	}
	*s.remaining--
	room := s.library.K - bits.OnesCount64(selected)
	candidates := s.available(selected)
	if covered == s.all {
		// Group caps define a partition matroid. An independent set can be
		// completed greedily, even with previously excluded redundant centers.
		for room > 0 {
			if candidates == 0 {
				return 0, true
			}
			selected |= candidates & -candidates
			room--
			candidates = s.available(selected)
		}
		return selected, true
	}
	candidates &^= excluded
	if room == 0 || candidates == 0 {
		return 0, true
	}
	uncovered := s.all &^ covered
	minimum := 65
	var options uint64
	for left := uncovered; left != 0; left &= left - 1 {
		i := bits.TrailingZeros64(left)
		eligible := s.cover[i] & candidates
		n := bits.OnesCount64(eligible)
		if n == 0 {
			return 0, true
		}
		if n < minimum {
			minimum = n
			options = eligible
		}
	}
	maxGain := 0
	for left := candidates; left != 0; left &= left - 1 {
		i := bits.TrailingZeros64(left)
		maxGain = max(maxGain, bits.OnesCount64(s.cover[i]&uncovered))
	}
	if room*maxGain < bits.OnesCount64(uncovered) {
		return 0, true
	}
	order := []int{}
	for options != 0 {
		i := bits.TrailingZeros64(options)
		order = append(order, i)
		options &= options - 1
	}
	sort.SliceStable(order, func(i, j int) bool {
		return bits.OnesCount64(s.cover[order[i]]&uncovered) > bits.OnesCount64(s.cover[order[j]]&uncovered)
	})
	for _, center := range order {
		answer, complete := s.solve(selected|(1<<center), covered|s.cover[center], excluded)
		if !complete || answer != 0 {
			return answer, complete
		}
		excluded |= 1 << center
	}
	return 0, true
}

func (s search) feasible() (uint64, bool) {
	var mask, covered uint64
	for _, i := range s.library.Required {
		mask |= 1 << i
		covered |= s.cover[i]
	}
	return s.solve(mask, covered, 0)
}

func optimize(l Library, budget int) (Solution, error) {
	if err := l.validate(); err != nil {
		return Solution{}, err
	}
	if budget < 1 {
		return Solution{}, fmt.Errorf("positive search budget required")
	}
	grid := map[float64]bool{}
	for _, row := range l.Sim {
		for _, x := range row {
			grid[x] = true
		}
	}
	levels := make([]float64, 0, len(grid))
	for x := range grid {
		levels = append(levels, x)
	}
	sort.Float64s(levels)
	remaining := budget
	// The minimum observed pairwise similarity always admits a panel.
	lo, hi := 0, len(levels)
	incumbent, _ := makeSearch(l, levels[0], &remaining).feasible()
	for hi-lo > 1 {
		mid := (hi + lo) / 2
		mask, complete := makeSearch(l, levels[mid], &remaining).feasible()
		if !complete {
			break
		}
		if mask != 0 {
			lo = mid
			incumbent = mask
		} else {
			hi = mid
		}
	}
	result := Solution{Visited: budget - remaining, UpperBound: levels[hi-1], Floor: 1}
	for bitsLeft := incumbent; bitsLeft != 0; bitsLeft &= bitsLeft - 1 {
		result.Selected = append(result.Selected, bits.TrailingZeros64(bitsLeft))
	}
	for _, row := range l.Sim {
		rep := result.Selected[0]
		for _, j := range result.Selected {
			if row[j] > row[rep] {
				rep = j
			}
		}
		result.Representative = append(result.Representative, rep)
		result.Similarity = append(result.Similarity, row[rep])
		result.Floor = math.Min(result.Floor, row[rep])
	}
	result.Exact = result.Floor == result.UpperBound
	return result, nil
}

func run() error {
	nodes := flag.Int("nodes", 2000000, "total branch-and-bound nodes across thresholds")
	flag.Parse()
	var l Library
	if err := json.NewDecoder(os.Stdin).Decode(&l); err != nil {
		return err
	}
	report, err := optimize(l, *nodes)
	if err != nil {
		return err
	}
	enc := json.NewEncoder(os.Stdout)
	enc.SetIndent("", "  ")
	return enc.Encode(report)
}
func main() {
	if err := run(); err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
}
