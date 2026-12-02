package main

import (
	"encoding/json"
	"flag"
	"fmt"
	"net"
	"os"
	"sort"
	"strconv"
	"strings"
	"sync"
	"time"
)

type result struct {
	Port    int    `json:"port"`
	State   string `json:"state"`
	Service string `json:"service"`
}

var serviceNames = map[int]string{
	21: "ftp", 22: "ssh", 23: "telnet", 25: "smtp", 53: "dns", 80: "http",
	110: "pop3", 111: "rpcbind", 135: "msrpc", 139: "netbios", 143: "imap",
	161: "snmp", 389: "ldap", 443: "https", 445: "smb", 465: "smtps",
	587: "submission", 636: "ldaps", 873: "rsync", 993: "imaps", 995: "pop3s",
	1080: "socks", 1433: "mssql", 1521: "oracle", 2049: "nfs", 2375: "docker",
	2376: "docker-tls", 3000: "dev-http", 3306: "mysql", 3389: "rdp",
	5432: "postgres", 5900: "vnc", 6379: "redis", 8000: "http-alt",
	8080: "http-proxy", 8443: "https-alt", 9000: "http-alt", 9200: "elasticsearch",
	11211: "memcached", 27017: "mongodb",
}

func parsePorts(spec string) ([]int, error) {
	seen := map[int]bool{}
	for _, chunk := range strings.Split(spec, ",") {
		chunk = strings.TrimSpace(chunk)
		if chunk == "" {
			continue
		}
		if strings.Contains(chunk, "-") {
			parts := strings.SplitN(chunk, "-", 2)
			start, err1 := strconv.Atoi(strings.TrimSpace(parts[0]))
			end, err2 := strconv.Atoi(strings.TrimSpace(parts[1]))
			if err1 != nil || err2 != nil {
				return nil, fmt.Errorf("bad port range: %s", chunk)
			}
			if start > end {
				start, end = end, start
			}
			for p := start; p <= end; p++ {
				if p > 0 && p < 65536 {
					seen[p] = true
				}
			}
		} else {
			p, err := strconv.Atoi(chunk)
			if err != nil {
				return nil, fmt.Errorf("bad port: %s", chunk)
			}
			if p > 0 && p < 65536 {
				seen[p] = true
			}
		}
	}
	ports := make([]int, 0, len(seen))
	for p := range seen {
		ports = append(ports, p)
	}
	sort.Ints(ports)
	return ports, nil
}

func serviceName(port int) string {
	if name, ok := serviceNames[port]; ok {
		return name
	}
	return "unknown"
}

func main() {
	host := flag.String("host", "", "target host or IP")
	portSpec := flag.String("ports", "1-1024", "ports: 1-1024, 22,80,443")
	workers := flag.Int("workers", 200, "concurrent workers")
	timeoutMs := flag.Int("timeout", 1000, "connect timeout in milliseconds")
	asJSON := flag.Bool("json", false, "emit JSON")
	flag.Parse()

	if *host == "" {
		fmt.Fprintln(os.Stderr, "-host is required")
		os.Exit(2)
	}

	ports, err := parsePorts(*portSpec)
	if err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(2)
	}
	if *workers < 1 {
		*workers = 1
	}
	timeout := time.Duration(*timeoutMs) * time.Millisecond

	tasks := make(chan int)
	results := make(chan result, len(ports))
	var wg sync.WaitGroup

	for i := 0; i < *workers; i++ {
		wg.Add(1)
		go func() {
			defer wg.Done()
			for port := range tasks {
				address := net.JoinHostPort(*host, strconv.Itoa(port))
				conn, dialErr := net.DialTimeout("tcp", address, timeout)
				if dialErr == nil {
					conn.Close()
					results <- result{Port: port, State: "open", Service: serviceName(port)}
				}
			}
		}()
	}

	go func() {
		for _, port := range ports {
			tasks <- port
		}
		close(tasks)
		wg.Wait()
		close(results)
	}()

	found := make([]result, 0)
	for item := range results {
		found = append(found, item)
	}
	sort.Slice(found, func(i, j int) bool { return found[i].Port < found[j].Port })

	if *asJSON {
		encoder := json.NewEncoder(os.Stdout)
		encoder.SetIndent("", "  ")
		encoder.Encode(found)
		return
	}

	if len(found) == 0 {
		fmt.Println("[-] no open ports found")
		return
	}
	for _, item := range found {
		fmt.Printf("[+] %d/tcp open  %s\n", item.Port, item.Service)
	}
	fmt.Printf("\n[*] %d open ports\n", len(found))
}
