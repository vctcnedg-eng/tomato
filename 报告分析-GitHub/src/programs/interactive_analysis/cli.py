# -*- coding: utf-8 -*-
"""
负责跟用户对话的循环
流程跑到 interrupt() 的时候会停下来，这里负责把问题打印出来，
把用户输入的答案传回去，然后继续跑。
这个 interrupt/resume 的写法查了好多资料才搞明白，
一开始老是报错说要用 checkpointer，搞了半天
"""
import os
import sys
from langgraph.types import Command

_PROG_DIR = os.path.dirname(os.path.abspath(__file__))
_SRC_DIR = os.path.dirname(os.path.dirname(os.path.dirname(_PROG_DIR)))
for _p in (_PROG_DIR, _SRC_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)
from workflow import build_graph

THREAD_ID = 'interactive-session'


def run():
    graph = build_graph()
    config = {"configurable": {"thread_id": THREAD_ID}}
    # 第一次运行传初始任务，之后传用户回答
    initial = {"task": "交互式行业指数分析"}
    user_input = None

    print("=" * 56)
    print("交互式分析开始（人工协作模式 · LangGraph）")
    print("流程: 自动速览 → 人工定重点 → 自动深挖 → 人工审阅 → 自动落盘")
    print("=" * 56)

    while True:
        # 传 Command(resume=回答) 就是在告诉流程"用户的回答是这个，继续吧"
        events = graph.stream(
            Command(resume=user_input) if user_input is not None else initial,
            config,
        )
        user_input = None

        for event in events:
            for node, value in event.items():
                if node == "__interrupt__":
                    # 到这里说明流程暂停了，把问题给用户看
                    payload = value[0].value
                    print("\n" + "=" * 56)
                    print(payload.get("question", ""))
                    if payload.get("hint"):
                        print(f"提示: {payload['hint']}")
                    print("=" * 56)
                    try:
                        user_input = input("> ").strip()
                    except EOFError:
                        user_input = ""  # 没输入就当作直接回车

        if user_input is None:
            break  # 没有新的暂停点，流程跑完了

    print("\n" + "=" * 56)
    print("流程完成，报告已写入 output/agent/ 目录")
    print("=" * 56)


if __name__ == '__main__':
    run()
