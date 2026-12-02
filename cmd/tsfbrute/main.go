package main

import (
	"bufio"
	"crypto/md5"
	"crypto/sha1"
	"crypto/sha256"
	"crypto/sha512"
	"encoding/hex"
	"flag"
	"fmt"
	"hash"
	"os"
	"runtime"
	"strings"
	"sync"
	"sync/atomic"
	"time"
)

var lengthToType = map[int]string{
	32:  "md5",
	40:  "sha1",
	56:  "sha224",
	64:  "sha256",
	96:  "sha384",
	128: "sha512",
}

func newHasher(kind string) func() hash.Hash {
	switch kind {
	case "md5":
		return md5.New
	case "sha1":
		return sha1.New
	case "sha224":
		return sha256.New224
	case "sha256":
		return sha256.New
	case "sha384":
		return sha512.New384
	case "sha512":
		return sha512.New
	}
	return nil
}

func main() {
	target := flag.String("hash", "", "hash digest to crack")
	kind := flag.String("type", "", "md5, sha1, sha224, sha256, sha384, sha512 (auto when blank)")
	wordlist := flag.String("wordlist", "-", "wordlist path, - for stdin")
	workers := flag.Int("workers", runtime.NumCPU(), "concurrent workers")
	flag.Parse()

	if *target == "" {
		fmt.Fprintln(os.Stderr, "-hash is required")
		os.Exit(2)
	}
	needle := strings.ToLower(strings.TrimSpace(*target))
	algo := *kind
	if algo == "" {
		algo = lengthToType[len(needle)]
	}
	if newHasher(algo) == nil {
		fmt.Fprintf(os.Stderr, "unsupported hash type: %s\n", algo)
		os.Exit(2)
	}
	if *workers < 1 {
		*workers = 1
	}

	var input *os.File
	if *wordlist == "-" {
		input = os.Stdin
	} else {
		file, err := os.Open(*wordlist)
		if err != nil {
			fmt.Fprintf(os.Stderr, "cannot open wordlist: %v\n", err)
			os.Exit(2)
		}
		defer file.Close()
		input = file
	}

	fmt.Printf("[*] algorithm : %s\n[*] target    : %s\n", algo, needle)

	lines := make(chan string, *workers*4)
	done := make(chan struct{})
	var count int64
	var stop atomic.Bool
	var wg sync.WaitGroup

	for i := 0; i < *workers; i++ {
		wg.Add(1)
		go func() {
			defer wg.Done()
			h := newHasher(algo)()
			for candidate := range lines {
				if stop.Load() {
					continue
				}
				h.Reset()
				h.Write([]byte(candidate))
				if hex.EncodeToString(h.Sum(nil)) == needle {
					stop.Store(true)
					fmt.Printf("\n[+] cracked after %d tries: %s\n", atomic.LoadInt64(&count), candidate)
					os.Exit(0)
				}
			}
		}()
	}

	go func() {
		ticker := time.NewTicker(time.Second)
		defer ticker.Stop()
		start := time.Now()
		for {
			select {
			case <-ticker.C:
				doneCount := atomic.LoadInt64(&count)
				rate := float64(doneCount) / time.Since(start).Seconds()
				fmt.Fprintf(os.Stderr, "\r[*] %d tried (%.0f/s)", doneCount, rate)
			case <-done:
				return
			}
		}
	}()

	scanner := bufio.NewScanner(input)
	scanner.Buffer(make([]byte, 0, 64*1024), 1024*1024)
	for scanner.Scan() {
		if stop.Load() {
			break
		}
		atomic.AddInt64(&count, 1)
		lines <- scanner.Text()
	}
	close(lines)
	wg.Wait()
	close(done)

	fmt.Fprintf(os.Stderr, "\n[-] no match after %d tries\n", atomic.LoadInt64(&count))
}
