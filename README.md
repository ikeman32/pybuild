# pybuild

A zero-dependency Python-to-C17 transpiler and cross-compiler with a built-in self-test suite. `pybuild` parses type-annotated Python scripts using the standard library `ast` module, emits self-contained C17 source code, and compiles stripped standalone binaries for Linux (`x86_64` and static `ARM64`), Windows (`x86_64`), and macOS (`ARM64` and `x86_64`).

## System Requirements

| Component | Version / Details | Required For |
| :--- | :--- | :--- |
| **Python** | 3.10+ (standard library only; zero `pip` packages) | Running `pybuild` and AST transpilation |
| **GCC** | GCC 9+ (or any C17-compliant compiler) | Native Linux `x86_64` builds (`-t linux`) |
| **Zig** | Zig 0.11+ (`zig cc` on `PATH`) | Cross-compiling `-t arm64`, `-t windows`, `-t macos`, `-t macos-x64`, and `-t all` |

### Installing Requirements (Debian / Ubuntu / Linux Mint)

```bash
# Install Python 3 and GCC
sudo apt update && sudo apt install -y python3 gcc

# Install Zig (x86_64 Linux)
mkdir -p ~/.local/bin
wget -qO- https://ziglang.org/download/0.13.0/zig-linux-x86_64-0.13.0.tar.xz | tar -xJ -C ~/.local/
ln -sf ~/.local/zig-linux-x86_64-0.13.0/zig ~/.local/bin/zig
```

### Installing `pybuild`

**Linux / macOS:**

```bash
chmod +x install.sh
./install.sh
```

*(Installs to `~/.local/bin/pybuild` after running the verification suite. Override destination with `PREFIX=/usr/local/bin ./install.sh`.)*

**Windows (PowerShell):**

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\install.ps1
```

*(Installs to `%LOCALAPPDATA%\Programs\pybuild`, generates a `pybuild.cmd` shim, and adds it to your User `PATH`.)*

## CLI Usage

```bash
pybuild <script.py> [options]
```

| Flag | Default | Description |
| :--- | :--- | :--- |
| `-t`, `--target` | `linux` | Target platform: `c-only`, `linux`, `arm64`, `windows`, `macos`, `macos-arm64`, `macos-x64`, or `all` |
| `-r`, `--release-dir` | `./release` | Base output directory (`release/<os>/`) |
| `-o`, `--output` | `<script_stem>` | Custom output binary filename (ignored when `-t all` is used) |
| `--clean-c` | `false` | Delete the intermediate `.c` file after successful compilation |

### Output Directory Layout (`-t all`)

```text
release/
├── arm64/
│   └── my_tool          # Static aarch64-linux-musl binary
├── linux/
│   └── my_tool          # Native x86_64 ELF binary
├── macos/
│   └── my_tool          # aarch64-macos Mach-O binary (Apple Silicon)
├── macos-x64/
│   └── my_tool          # x86_64-macos Mach-O binary (Intel Macs & Darling)
└── windows/
    └── my_tool.exe      # Stripped x86_64 PE executable (no .pdb files)
```

### Cross-Platform Testing & macOS Notes

* **Windows on Linux (Wine):** Run `wine ./release/windows/my_tool.exe` to execute Windows PE binaries directly on Linux.
* **macOS on Linux (Darling):** Darling supports Intel `x86_64-macos` binaries. Build with `-t macos-x64` and run via `darling shell ./release/macos-x64/my_tool`.
* **Running on Apple Silicon Macs:** macOS requires an ad-hoc signature for unsigned cross-compiled `arm64` binaries before execution:
  ```bash
  xattr -d com.apple.quarantine ./my_tool 2>/dev/null || true
  codesign --force --deep --sign - ./my_tool
  ./my_tool
  ```

## Supported Python Subset

### Types & Annotations
* **Scalars:** `int` (`int64_t`), `float` (`double`), `bool` (`bool`), `str` (`const char *`), `None` (`void`)
* **Lists:** `list[int]`, `list[float]`, `list[str]`
* **Dictionaries:** `dict[str, int]`, `dict[str, str]`
* **Tuples:** `tuple[T1, T2, ...]` (for multiple return values and unpacking)

### Control Flow & Functions
* `if` / `elif` / `else`, `while`, `break`, `continue`
* `for i in range(stop)`, `for i in range(start, stop, step)`
* `for item in typed_list`, `for key in typed_dict`, `for arg in sys.argv`, `for line in file_handle`
* Typed functions (`def compute(x: int) -> float:`) and `if __name__ == "__main__":` entry guards (`def main()` is automatically renamed to `_py_main` in C to prevent entry-point collisions)

### Operators & Built-ins
* **Math & Bitwise:** `+`, `-`, `*`, `/` (float division), `//` (integer floor division), `%`, `**`, `&`, `|`, `^`, `<<`, `>>`
* **Comparisons & Membership:** `==`, `!=` (value comparison via `strcmp` for strings), `<`, `<=`, `>`, `>=`, `in`, `not in`
* **Built-ins:** `print(...)`, `len(...)`, `int(...)`, `float(...)`, `str(...)`, `input(prompt)`, `open(path, mode)`

### Strings & f-Strings
* **f-Strings:** `f"Count={n}, Avg={avg:.2f}"` (supports format specifiers such as `.2f`, `04d`, `x`)
* **Operations:** Concatenation (`a + b`), slicing (`s[start:stop]` with negative indices), substring checks (`"sub" in s`)
* **Methods:** `.strip()`, `.lower()`, `.upper()`, `.startswith(p)`, `.endswith(s)`, `.find(sub)`, `.replace(old, new)`, `.split(sep)`

### Collections & File I/O
* **Lists (`list[T]`):** Literal initialization (`[1, 2, 3]`), `.append(x)`, `.pop()`, indexing (`arr[0]`, `arr[-1]`), item assignment (`arr[i] = v`)
* **Dicts (`dict[str, int | str]`):** Literal initialization (`{"a": 1}`), `d[k] = v`, `d[k]`, `d.get(k, default)`
* **Context-Managed Files:** `with open(path, "r") as f:` and `with open(path, "w") as f:` with `.read()`, `.readline()`, `.write(text)`, and line iteration (`for line in f:`)

### Standard Library Mappings
* **`sys`:** `sys.argv` (`list[str]`), `sys.exit(code)`
* **`math`:** `sqrt`, `sin`, `cos`, `tan`, `log`, `exp`, `pow`, `floor`, `ceil`, `fabs`, `pi`, `e`
* **`os.path`:** `os.path.exists(p)`, `os.path.isfile(p)`, `os.path.isdir(p)`
* **`time`:** `time.time()`, `time.sleep(seconds)`
* **`random`:** `random.seed(n)`, `random.random()`, `random.randint(a, b)`

## Example Script (`demo.py`)

```python
#!/usr/bin/env python3
import math
import sys


def bounds(nums: list[int]) -> tuple[int, int]:
    lo: int = nums[0]
    hi: int = nums[0]
    for n in nums:
        if n < lo:
            lo = n
        if n > hi:
            hi = n
    return (lo, hi)


def main() -> None:
    scores: dict[str, int] = {"alice": 92, "bob": 85}
    scores["charlie"] = 97

    lo, hi = bounds([14, 3, 29, 8])
    hyp: float = math.sqrt(3.0 * 3.0 + 4.0 * 4.0)
    print(f"Charlie={scores['charlie']}, Bounds=({lo}, {hi}), Hyp={hyp:.1f}, Args={len(sys.argv)}")


if __name__ == "__main__":
    main()
```

Compile and run:

```bash
pybuild demo.py -t all
./release/linux/demo
```