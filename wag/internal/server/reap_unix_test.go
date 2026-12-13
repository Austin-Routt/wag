//go:build unix

package server

import (
	"os/exec"
	"syscall"
	"testing"
	"time"
)

// A helper the server starts (the file manager, for "open this folder") is
// waited for. Started and never waited for, it stayed in the process table,
// defunct, until the server exited: the review of 13 December 2026 found one
// under a server whose store had been opened once. A defunct process still
// answers signal 0; one that was waited for does not exist.
func TestAHelperIsReaped(t *testing.T) {
	path, err := exec.LookPath("true")
	if err != nil {
		t.Skip("no true(1) on this computer")
	}
	cmd := exec.Command(path)
	if err := startAndReap(cmd); err != nil {
		t.Fatal(err)
	}
	pid := cmd.Process.Pid
	deadline := time.Now().Add(5 * time.Second)
	for time.Now().Before(deadline) {
		if syscall.Kill(pid, 0) != nil {
			return // gone: it was waited for
		}
		time.Sleep(20 * time.Millisecond)
	}
	t.Errorf("process %d is still in the process table 5 s after it exited", pid)
}
