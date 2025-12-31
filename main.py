# main.py
import os
from dotenv import load_dotenv
from core.data_model import Product
from core.llm_engine import generate_ad_prompt
from core.image_engine import generate_image_from_prompt

# 加载环境变量
load_dotenv()

def main():
    print("🚀 AI 营销图生成器 - 启动中...")
    
    # 1. 模拟从数据库拉取数据 (Mock Database)
    # 实际项目中，这里会是 db.query("SELECT * FROM products WHERE id=1")
    my_product = Product(
        id="1001",
        name="极光运动跑鞋",
        category="运动鞋",
        features=["夜光材质", "气垫减震", "流线型设计"],
        target_audience="城市夜跑族"
    )
    
    print(f"\n📦 1.以此产品为例: {my_product.name}")
    
    # 2. 调用 LLM 生成 Prompt
    print("\n🧠 2.正在思考构图 (LLM)...")
    prompt = generate_ad_prompt(my_product)
    print(f"   -> 生成 Prompt: {prompt}")
    
    # 3. 调用生图引擎
    print("\n🎨 3.开始绘制图片...")
    image_url = generate_image_from_prompt(prompt)
    
    print("\n" + "="*30)
    print(f"🎉 最终成果链接: {image_url}")
    print("="*30)
    print("(请在浏览器中打开上面的链接查看结果)")

if __name__ == "__main__":
    main()