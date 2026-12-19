package main

import (
	"math"
	"math/bits"
	"math/rand"
	"testing"
)

func randomLibrary(rng *rand.Rand) Library {
	l := Library{K: 3, Required: []int{1}, Caps: map[string]int{"a": 1}, Groups: []string{"a", "b", "a", "a", "b", "b", "c", "c"}}
	for i := range l.Groups {
		row := make([]float64, len(l.Groups))
		row[i] = 1
		for j := 0; j < i; j++ {
			v := float64(rng.Intn(10)) / 10
			row[j] = v
			l.Sim[j][i] = v
		}
		l.Sim = append(l.Sim, row)
	}
	return l
}
func exhaustive(l Library) float64 {
	best := 0.
	for mask := 0; mask < 1<<len(l.Groups); mask++ {
		if bits.OnesCount(uint(mask)) != l.K || mask&2 == 0 {
			continue
		}
		count := 0
		for i, g := range l.Groups {
			if g == "a" && mask&(1<<i) != 0 {
				count++
			}
		}
		if count > 1 {
			continue
		}
		floor := 1.
		for _, row := range l.Sim {
			value := 0.
			for i, x := range row {
				if mask&(1<<i) != 0 {
					value = math.Max(value, x)
				}
			}
			floor = math.Min(floor, value)
		}
		best = math.Max(best, floor)
	}
	return best
}
func TestAgainstEnumeration(t *testing.T) {
	rng := rand.New(rand.NewSource(42))
	for k := 0; k < 200; k++ {
		l := randomLibrary(rng)
		want := exhaustive(l)
		r, err := optimize(l, 10000)
		if err != nil || !r.Exact || r.Floor != want {
			t.Fatal(k, r, err, want)
		}
		partial, _ := optimize(l, 2)
		if partial.Floor > want || partial.UpperBound < want {
			t.Fatal(k, partial, want)
		}
	}
}
func TestBoundaryBit(t *testing.T) {
	l := Library{K: 64}
	for i := 0; i < 64; i++ {
		l.Groups = append(l.Groups, "a")
		row := make([]float64, 64)
		row[i] = 1
		l.Sim = append(l.Sim, row)
	}
	r, err := optimize(l, 1000)
	if err != nil || r.Floor != 1 || len(r.Selected) != 64 {
		t.Fatal(r, err)
	}
}
func TestInvalid(t *testing.T) {
	l := randomLibrary(rand.New(rand.NewSource(7)))
	l.Required = []int{0, 2}
	if _, err := optimize(l, 100); err == nil {
		t.Fatal("must reject conflicting membership")
	}
}
