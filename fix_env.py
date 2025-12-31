# fix_env.py
import os

# 这里写你的配置，全是英文，不要有中文注释
content = """OPENAI_API_KEY=sk-test123456
IMAGE_GEN_API_KEY=test123456
"""

# 强制用 utf-8 编码写入文件
file_path = ".env"
try:
    with open(file_path, "w", encoding="utf-8") as f:
        f.write(content)
    print(f"✅ 成功！已重新生成 {file_path} 文件 (UTF-8格式)")
    print("现在你可以运行 main.py 了")
except Exception as e:
    print(f"❌ 失败: {e}")