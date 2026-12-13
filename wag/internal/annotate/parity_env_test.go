package annotate

import (
	"os"
	"strconv"
)

// parityEnv reads an integer knob of the validator parity test from the environment: WAG_PARITY_SEED (the seed of the
// seeded defects) and WAG_PARITY_N (how many), for a stress run beyond the committed 160 of seed 20261203.
func parityEnv(name string, def int64) int64 {
	if v, err := strconv.ParseInt(os.Getenv(name), 10, 64); err == nil && v >= 0 {
		return v
	}
	return def
}
