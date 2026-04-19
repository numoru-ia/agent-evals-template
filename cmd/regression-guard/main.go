package main

import (
	"flag"
	"fmt"
	"os"
)

func main() {
	baseline := flag.Float64("baseline", 0.80, "baseline score")
	pr := flag.Float64("pr", 0.0, "PR score")
	threshold := flag.Float64("threshold", 0.05, "max allowed regression")
	flag.Parse()

	delta := *pr - *baseline
	fmt.Printf("baseline=%.3f pr=%.3f delta=%+.3f\n", *baseline, *pr, delta)
	if delta < -*threshold {
		fmt.Fprintln(os.Stderr, "❌ regresión detectada: bloqueando merge")
		os.Exit(1)
	}
}
