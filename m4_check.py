"""M4-1 参数生效检查：打印实际生效的检索参数 + 库内块数。

跑法（项目根目录）：
    .venv\\Scripts\\python.exe m4_check.py

用途：每次改完 config.py / .env 之后先跑这个，确认改的值真的进来了。
纪律：本文件只用于「查参数」，不要往里塞业务流程；验证检索效果另建脚本。
"""

from retriever import show_params

show_params()
