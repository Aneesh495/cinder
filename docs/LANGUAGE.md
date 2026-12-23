# Cinder `c17-core` language and target contract

## Target

Cinder emits little-endian ELF64 relocatable objects for Linux x86-64. The data model is LP64: `char` is 8 bits, `short` is 16 bits, `int` is 32 bits, `long` and pointers are 64 bits, and `long long` is 64 bits. `char` is signed in the initial profile. Scalar alignment follows the documented System V profile. The compiler does not infer target widths from the host build's `sizeof` values.

The default object mode is non-PIC, non-PIE. `-fPIC` is rejected until a complete PIC relocation and ABI test set is implemented. The supported execution environment is Linux x86-64. macOS arm64 is a supported build host for frontend tools and cross-target object generation, not a claim of native AArch64 code generation.

## Supported profile boundary

The current implementation is intentionally staged. Required semantic families are tracked in `docs/FEATURES.json`; a family is only marked complete after source, semantic, native, and negative evidence exists. The initial end-to-end slice includes preprocessing macros, integer literals and expressions, scalar locals, typed pointer and object operations, function declarations/definitions, calls, returns, conditionals, loops, constant globals, inline struct/union layout, string-backed global arrays, aggregate initializer lists, compound literal lvalues, `_Static_assert` declarations, and local copy initialization, separate object emission, and direct x86-64 integer code generation.

Scalar conversions, float32/double operations and scalar ABI boundaries, pruned
SSA promotion, cyclic phi edge transfers, scoped typedefs/enums/tags, nested
declarators, fixed array layout, and canonical IR round trips are implemented.
See `CONVERSIONS.md`, `DECLARATIONS.md`, and `IR.md` for tested boundaries.
Aggregate assignment, conditional/comma results, and temporary member reads
use explicit object transfers. Fixed aggregate parameters and returns use the
System V INTEGER/SSE/MEMORY classes, whole-argument register rollback, and
hidden result pointers. Dynamic hosted `va_list` state supports loops, copies, helpers, promoted scalar
and aggregate arguments through the same ABI. Bitfields, debug information,
and some advanced C11/C17 constructs remain open. Named flexible array members
preserve their fixed header layout, initialization and ABI, with allocated
tail storage exercised by native tests. See `FLEXIBLE_ARRAYS.md`.
Long double, complex, atomics, thread-local execution, variable-length arrays,
GNU inline assembly/vector extensions, and C++ input are excluded and diagnosed.

## Undefined and unspecified behavior

Tests only compare defined programs or record an explicit ineligible classification. Signed overflow, invalid shifts, division by zero, unsequenced side effects, invalid lifetimes, out-of-bounds access, unspecified padding, raw pointer-address observations, and unconstrained NaN payloads are not equality oracles. Cinder's optimization passes must preserve the declared definedness preconditions.

Full-width integer address round trips preserve interpreter object authority
through integer operations and storage. Combining different authority domains
has a declared interpreter limitation, separate from native compilation. See
[`POINTER_WORDS.md`](POINTER_WORDS.md) for the model and its negative boundaries.

### Full-width integer boundary campaign

`make test-numeric` also runs `tests/test_integer_boundaries.py` against a freshly
built compiler. The matrix contains 220 pairs and 1,812 independent Python
integer comparisons per execution path, covering unsigned 32/64-bit wraparound,
variable and constant division/remainder/multiplication, constant and variable
shift counts at the width boundary, signed division truncated toward zero, and
mixed signed/unsigned usual arithmetic conversions. Volatile initialized inputs
prevent a purely constant-folded test; constant-operand variants additionally
exercise strength reduction. Negative signed values converted to unsigned use
an explicit modulo oracle. The campaign excludes undefined cases such as
`MIN / -1`, division by zero and full-width shifts.

Each pair is a separate diagnostic exit code. The same generated C is checked
against the independent Python oracle by Cinder's IR interpreter and original
ELF objects at both `-O0` and `-O2`. Linux x86-64 additionally links and runs
those objects and runs the available GCC/Clang reference compilers at both
levels. Other hosts check the interpreter and cross-emission only. A deliberately
wrong oracle value must produce a failing case on every executed path. This is
a bounded regression matrix, not an exhaustive proof of integer correctness.

To reproduce the optional static code-size experiment, run
`python3 tests/test_integer_boundaries.py build/cindercc --measure`. It uses
GNU objdump to count decoded instructions, division/shift instructions and
object bytes at each optimization level. Static counts are not dynamic
execution counts or runtime speed measurements.

## Diagnostics

Fatal lexical, preprocessing, semantic, unsupported-profile, verifier, and output errors produce a nonzero exit status and do not publish a new successful artifact. Diagnostics preserve a primary source range. Macro/include provenance is retained by the token model and is expanded as the implementation gains source-manager coverage.
