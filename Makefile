SHELL := bash
BIN   := bin
GO    := go

.PHONY: all build clean test fmt

all: build

build:
	@mkdir -p $(BIN)
	$(GO) build -trimpath -ldflags "-s -w" -o $(BIN)/tsfscan ./cmd/tsfscan
	$(GO) build -trimpath -ldflags "-s -w" -o $(BIN)/tsfbrute ./cmd/tsfbrute
	@echo "built $(BIN)/tsfscan and $(BIN)/tsfbrute"

clean:
	rm -rf $(BIN)

fmt:
	gofmt -w cmd

test:
	python3 -m compileall -q tsf
	python3 tests/smoke.py
	$(GO) vet ./...
	@echo "ok"
