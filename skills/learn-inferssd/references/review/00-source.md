# 两次槽位预算修改

提示 1　先分别算三层的实际合计和按最大层预留的合计。
提示 2　请读者在两份 diff 中各指出一个改变的量，区分主机读取与设备权重。

核对　假设中 7 × 3 = 21，实际 15，多留 6 个单位。这个数字不代表真实设备节省量。[主机修改](https://github.com/wici-ai/inferssd/pull/449/files)与[GPU 修改](https://github.com/wici-ai/inferssd/pull/451/files)可由读者打开，再对照[固定版本的估算函数](https://github.com/wici-ai/inferssd/blob/b77d3a76223008d16fd0bbf9e4b6ea8c52eb6707/framework/src/inferssd/strategy/routing.py#L41-L57)。追问不能整除时怎样约束平均预算。

笔记　写明谁依赖估算和查到的证据，未查看的改动标成待核对。下一章复现基线。
