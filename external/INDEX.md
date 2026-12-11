# External index — pointers only

每个条目只有三样：**出处**（OEIS 条目 + 许可 + 抓取时间 + 修订号）、**我方两级验收**（S1 陈述 / S2 证明）、**状态**。我们没有搬运 OEIS 的语料库，也不声称这些恒等式是我们的结论。

- 许可：CC-BY-SA-4.0（署名：The Online Encyclopedia of Integer Sequences, https://oeis.org/）
- 条目：51 张（主卡 50 + 子卡 1）
- 抓取时间：2026-12-11T21:05:46+08:00

## 两级验收（不可合并）

| 阶段 | 判定 | 产出状态 |
|---|---|---|
| S1 陈述 | `Statement.lean` 定义 `target : Prop` 且 `#check` 通过；无 `sorry`、无 `axiom`；`origin.json` 的 hash 与卡一致 | `ARTIFACT_STATED` |
| S2 证明 | `Proof.lean` 给出 `theorem proof : target`；`lake build` exit 0；`#print axioms` 仅 propext / Classical.choice / Quot.sound | `CLOSED` |

**只过 S1 的卡永远不是可跑卡，也不是闭合卡。**

## 清单

| 卡 | 出处 | 陈述（我方改写） | 状态 |
|---|---|---|---|
| `EXT-OEIS-0001` | [A000045](https://oeis.org/A000045) | Formalise in Lean 4, and prove, that the integer sequence A000045 (Fibonacci numbers: F(n) = F(n-1) + F(n-2) w | ARTIFACT_OPEN |
| `EXT-OEIS-0002` | [A000108](https://oeis.org/A000108) | Formalise in Lean 4, and prove, that the integer sequence A000108 (Catalan numbers: C(n) = binomial(2n,n)/(n+1 | ARTIFACT_OPEN |
| `EXT-OEIS-0003` | [A000110](https://oeis.org/A000110) | Formalise in Lean 4, and prove, that the integer sequence A000110 (Bell or exponential numbers: number of ways | ARTIFACT_OPEN |
| `EXT-OEIS-0004` | [A000984](https://oeis.org/A000984) | Formalise in Lean 4, and prove, that the integer sequence A000984 (Central binomial coefficients: binomial(2*n | ARTIFACT_OPEN |
| `EXT-OEIS-0005` | [A001147](https://oeis.org/A001147) | Formalise in Lean 4, and prove, that the integer sequence A001147 (Double factorial of odd numbers: a(n) = (2* | ARTIFACT_OPEN |
| `EXT-OEIS-0006` | [A000142](https://oeis.org/A000142) | Formalise in Lean 4, and prove, that the integer sequence A000142 (Factorial numbers: n! = 1*2*3*4*...*n (orde | ARTIFACT_OPEN |
| `EXT-OEIS-0007` | [A000079](https://oeis.org/A000079) | Formalise in Lean 4, and prove, that the integer sequence A000079 (Powers of 2: a(n) = 2^n) satisfies the clos | ARTIFACT_OPEN |
| `EXT-OEIS-0008` | [A000203](https://oeis.org/A000203) | Formalise in Lean 4, and prove, that the integer sequence A000203 (a(n) = sigma(n), the sum of the divisors of | ARTIFACT_OPEN |
| `EXT-OEIS-0009` | [A000005](https://oeis.org/A000005) | Formalise in Lean 4, and prove, that the integer sequence A000005 (d(n) (also called tau(n) or sigma_0(n)), th | ARTIFACT_OPEN |
| `EXT-OEIS-0010` | [A000010](https://oeis.org/A000010) | Formalise in Lean 4, and prove, that the integer sequence A000010 (Euler totient function phi(n): count number | ARTIFACT_OPEN |
| `EXT-OEIS-0011` | [A000041](https://oeis.org/A000041) | Formalise in Lean 4, and prove, that the integer sequence A000041 (a(n) is the number of partitions of n (the  | ARTIFACT_OPEN |
| `EXT-OEIS-0012` | [A000931](https://oeis.org/A000931) | Formalise in Lean 4, and prove, that the integer sequence A000931 (Padovan sequence (or Padovan numbers): a(n) | ARTIFACT_OPEN |
| `EXT-OEIS-0013` | [A001353](https://oeis.org/A001353) | Formalise in Lean 4, and prove, that the integer sequence A001353 (a(n) = 4*a(n-1) - a(n-2) with a(0) = 0, a(1 | ARTIFACT_OPEN |
| `EXT-OEIS-0014` | [A001519](https://oeis.org/A001519) | Formalise in Lean 4, and prove, that the integer sequence A001519 (a(n) = 3*a(n-1) - a(n-2) for n >= 2, with a | ARTIFACT_OPEN |
| `EXT-OEIS-0015` | [A001006](https://oeis.org/A001006) | Formalise in Lean 4, and prove, that the integer sequence A001006 (Motzkin numbers: number of ways of drawing  | ARTIFACT_OPEN |
| `EXT-OEIS-0016` | [A005043](https://oeis.org/A005043) | Formalise in Lean 4, and prove, that the integer sequence A005043 (Riordan numbers: a(n) = (n-1)*(2*a(n-1) + 3 | ARTIFACT_OPEN |
| `EXT-OEIS-0017` | [A006318](https://oeis.org/A006318) | Formalise in Lean 4, and prove, that the integer sequence A006318 (Large Schröder numbers (or large Schroeder  | ARTIFACT_OPEN |
| `EXT-OEIS-0018` | [A001003](https://oeis.org/A001003) | Formalise in Lean 4, and prove, that the integer sequence A001003 (Schroeder's second problem (generalized par | ARTIFACT_OPEN |
| `EXT-OEIS-0019` | [A000670](https://oeis.org/A000670) | Formalise in Lean 4, and prove, that the integer sequence A000670 (Fubini numbers: number of preferential arra | ARTIFACT_OPEN |
| `EXT-OEIS-0020` | [A000166](https://oeis.org/A000166) | Formalise in Lean 4, and prove, that the integer sequence A000166 (Subfactorial or rencontres numbers, or dera | ARTIFACT_OPEN |
| `EXT-OEIS-0021` | [A000292](https://oeis.org/A000292) | Formalise in Lean 4, and prove, that the integer sequence A000292 (Tetrahedral (or triangular pyramidal) numbe | ARTIFACT_OPEN |
| `EXT-OEIS-0022` | [A000330](https://oeis.org/A000330) | Formalise in Lean 4, and prove, that the integer sequence A000330 (Square pyramidal numbers: a(n) = 0^2 + 1^2  | ARTIFACT_OPEN |
| `EXT-OEIS-0023` | [A000537](https://oeis.org/A000537) | Formalise in Lean 4, and prove, that the integer sequence A000537 (Sum of first n cubes; or n-th triangular nu | ARTIFACT_OPEN |
| `EXT-OEIS-0024` | [A001110](https://oeis.org/A001110) | Formalise in Lean 4, and prove, that the integer sequence A001110 (Square triangular numbers: numbers that are | ARTIFACT_OPEN |
| `EXT-OEIS-0025` | [A001653](https://oeis.org/A001653) | Formalise in Lean 4, and prove, that the integer sequence A001653 (Numbers k such that 2*k^2 - 1 is a square)  | ARTIFACT_OPEN |
| `EXT-OEIS-0026` | [A001844](https://oeis.org/A001844) | Formalise in Lean 4, and prove, that the integer sequence A001844 (Centered square numbers: a(n) = 2*n*(n+1)+1 | ARTIFACT_OPEN |
| `EXT-OEIS-0027` | [A001906](https://oeis.org/A001906) | Formalise in Lean 4, and prove, that the integer sequence A001906 (F(2n) = bisection of Fibonacci sequence: a( | ARTIFACT_OPEN |
| `EXT-OEIS-0028` | [A002487](https://oeis.org/A002487) | Formalise in Lean 4, and prove, that the integer sequence A002487 (Stern's diatomic series (or Stern-Brocot se | ARTIFACT_OPEN |
| `EXT-OEIS-0029` | [A002620](https://oeis.org/A002620) | Formalise in Lean 4, and prove, that the integer sequence A002620 (Quarter-squares: a(n) = floor(n/2)*ceiling( | ARTIFACT_OPEN |
| `EXT-OEIS-0030` | [A003418](https://oeis.org/A003418) | Formalise in Lean 4, and prove, that the integer sequence A003418 (Least common multiple (or LCM) of {1, 2, .. | ARTIFACT_OPEN |
| `EXT-OEIS-0031` | [A000111](https://oeis.org/A000111) | Formalise in Lean 4, and prove, that the integer sequence A000111 (Euler or up/down numbers: e.g.f. sec(x) + t | ARTIFACT_OPEN |
| `EXT-OEIS-0032` | [A002110](https://oeis.org/A002110) | Formalise in Lean 4, and prove, that the integer sequence A002110 (Primorial numbers (first definition): produ | ARTIFACT_OPEN |
| `EXT-OEIS-0033` | [A006882](https://oeis.org/A006882) | Formalise in Lean 4, and prove, that the integer sequence A006882 (Double factorials n!!: a(n) = n*a(n-2) for  | ARTIFACT_OPEN |
| `EXT-OEIS-0034` | [A007504](https://oeis.org/A007504) | Formalise in Lean 4, and prove, that the integer sequence A007504 (Sum of the first n primes) satisfies the cl | ARTIFACT_OPEN |
| `EXT-OEIS-0035` | [A008683](https://oeis.org/A008683) | Formalise in Lean 4, and prove, that the integer sequence A008683 (Möbius (or Moebius) function mu(n). mu(1) = | ARTIFACT_OPEN |
| `EXT-OEIS-0036` | [A000593](https://oeis.org/A000593) | Formalise in Lean 4, and prove, that the integer sequence A000593 (Sum of odd divisors of n) satisfies the clo | ARTIFACT_OPEN |
| `EXT-OEIS-0037` | [A001157](https://oeis.org/A001157) | Formalise in Lean 4, and prove, that the integer sequence A001157 (a(n) = sigma_2(n): sum of squares of diviso | ARTIFACT_OPEN |
| `EXT-OEIS-0038` | [A001221](https://oeis.org/A001221) | Formalise in Lean 4, and prove, that the integer sequence A001221 (Number of distinct primes dividing n (also  | ARTIFACT_OPEN |
| `EXT-OEIS-0039` | [A001222](https://oeis.org/A001222) | Formalise in Lean 4, and prove, that the integer sequence A001222 (Number of prime divisors of n counted with  | ARTIFACT_OPEN |
| `EXT-OEIS-0040` | [A000120](https://oeis.org/A000120) | Formalise in Lean 4, and prove, that the integer sequence A000120 (Ones-counting sequence: number of 1's in bi | ARTIFACT_OPEN |
| `EXT-OEIS-0041` | [A000788](https://oeis.org/A000788) | Formalise in Lean 4, and prove, that the integer sequence A000788 (Total number of 1's in binary expansions of | ARTIFACT_OPEN |
| `EXT-OEIS-0042` | [A001405](https://oeis.org/A001405) | Formalise in Lean 4, and prove, that the integer sequence A001405 (a(n) = binomial(n, floor(n/2))) satisfies t | ARTIFACT_OPEN |
| `EXT-OEIS-0043` | [A002212](https://oeis.org/A002212) | Formalise in Lean 4, and prove, that the integer sequence A002212 (Number of restricted hexagonal polyominoes  | ARTIFACT_OPEN |
| `EXT-OEIS-0044` | [A005773](https://oeis.org/A005773) | Formalise in Lean 4, and prove, that the integer sequence A005773 (Number of directed animals of size n (or di | ARTIFACT_OPEN |
| `EXT-OEIS-0045` | [A006134](https://oeis.org/A006134) | Formalise in Lean 4, and prove, that the integer sequence A006134 (a(n) = Sum_{k=0..n} binomial(2*k,k)) satisf | ARTIFACT_OPEN |
| `EXT-OEIS-0046` | [A001850](https://oeis.org/A001850) | Formalise in Lean 4, and prove, that the integer sequence A001850 (Central Delannoy numbers: a(n) = Sum_{k=0.. | ARTIFACT_OPEN |
| `EXT-OEIS-0047` | [A000522](https://oeis.org/A000522) | Formalise in Lean 4, and prove, that the integer sequence A000522 (Total number of ordered k-tuples (k=0..n) o | ARTIFACT_OPEN |
| `EXT-OEIS-0048` | [A000217](https://oeis.org/A000217) | Formalise in Lean 4, and prove, that the integer sequence A000217 (Triangular numbers: a(n) = binomial(n+1,2)  | ARTIFACT_OPEN |
| `EXT-OEIS-0049` | [A000032](https://oeis.org/A000032) | Formalise in Lean 4, and prove, that the integer sequence A000032 (Lucas numbers beginning at 2: L(n) = L(n-1) | ARTIFACT_OPEN |
| `EXT-OEIS-0050` | [A005408](https://oeis.org/A005408) | Formalise in Lean 4, and prove, that the integer sequence A005408 (The odd numbers: a(n) = 2*n + 1) satisfies  | ARTIFACT_OPEN |
| `EXT-OEIS-0108-L1` | [A000108](https://oeis.org/A000108) | Formalise in Lean 4, and prove, that the sequence A000108 (Catalan numbers) satisfies the recurrence Recurrenc | ARTIFACT_OPEN |

## 怎么交

```
python tools/lean_stage_check.py <card_id> <提交目录> --root .
# 提交目录里应有：Statement.lean / origin.json /（S2）Proof.lean
# PR trailer:  Agent: <your-name> <key-fingerprint>
```
