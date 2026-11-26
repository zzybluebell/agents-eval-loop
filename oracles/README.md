# L2 oracles：性质测试和差分测试

每道 QuixBugs 题在 `programs/<题名>.py` 里有一个 oracle，包含三样东西：

| 名字 | 是什么 |
|---|---|
| `ARGS` | Hypothesis 输入生成器，只生成 docstring 允许的输入 |
| `check(args, out)` | **L2a 性质测试**：只依据 docstring 判断输出对不对，不看参考实现 |
| `same(got, want, args)`（可选） | **L2b 差分测试**的比较方式；没有这个函数时要求和参考实现输出完全相同 |

沙箱会用 `support/` 下的模板为每道题生成两个 pytest 文件：L2a 调 `check`，L2b 把候选代码和 QuixBugs 正确版放在同一批输入上比对。

## 写 oracle 的规则

1. **L2a 不看参考实现。** 每个文件开头的 docstring 都标了检查属于哪一类：
   - (P) 纯性质。例如排序：输出有序，并且和输入元素相同；
   - (D) 按 docstring 的定义直接算。例如 `kth` 的定义就是 `sorted(arr)[k]`，或者在小输入上穷举。

   levenshtein 等少数题的 docstring 本身就是一个递推定义，按定义算等于把实现又写了一遍，这类题的 L2a 接近差分测试，文件里已经写明。
2. **L2b 默认要求和参考实现完全一样**，只有 docstring 明确允许多种答案时才放宽。目前放宽的有：
   - find_in_sorted、最长公共子序列、sqrt、最小生成树、拓扑排序：接受任何合法答案；
   - 链表题：返回的节点是副本，按节点的值比较。
3. **输入只生成 docstring 允许的。** 如果 QuixBugs 的正确版在某些合法输入上自己就会出错，生成器会避开这些输入，并在 `benchmarks/derived/reference_issues.json` 里记录原因。目前有 4 题：
   - shortest_path_length 的正确版本身算错，已整题排除；
   - wrap、shortest_path_lengths、shortest_paths 三题收窄了输入范围。
4. **先过自检门。** `python -m harness.oracle_check` 用多个种子、每次 2,000 个例子跑正确版，正确版必须全部通过，否则说明 oracle 会误杀正确代码。

## 你审查时可以重点看

- 每个文件开头的 docstring：它说明了检查了什么、输入范围是什么。
- `check` 里的断言。每条断言后面的字符串，就是失败时会显示的大白话。

如果写这些 oracle 的和被测 Agent 是同一类模型，两者可能有相同的盲点：写 oracle 时没想到要检查的性质，Agent 也可能想不到。E1 的变异得分会度量这些 oracle 实际有多强，但抓不住"大家都没想到"的那类问题。
