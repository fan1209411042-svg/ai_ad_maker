import os
from openai import OpenAI
from .data_model import Product

# 设为 False，我们要玩真的了！
MOCK_MODE = False 

def generate_ad_prompt(product: Product) -> str:
    """
    输入：产品对象
    输出：英文的 Stable Diffusion 提示词
    """
    if MOCK_MODE:
        return f"Best quality, masterpiece, product photography of {product.name}, soft lighting, 4k"

    # 1. 初始化客户端 (接入硅基流动)
    client = OpenAI(
        api_key=os.getenv("OPENAI_API_KEY"), # 自动读取 .env
        base_url="https://api.siliconflow.cn/v1" # <--- 关键！切换到国内服务地址
    )

    system_prompt = """
    你是一个专业的 AI 绘画提示词专家。
    请根据用户提供的产品信息，编写一段适用于 FLUX.1 模型的英文 Prompt。
    
    格式要求：
    1. 只输出英文提示词，不要标题，不要解释。
    2. 包含: 主体描述 + 材质细节 + 灯光氛围 + 背景风格 (High quality, Photorealistic)。
    3. 这是一个商业摄影图。
    """

    print(f"🧠 [LLM] 正在思考 {product.name} 的创意方案...")
    
    try:
        response = client.chat.completions.create(
            model="deepseek-ai/DeepSeek-V3", # 使用强大的 DeepSeek 模型
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": product.to_prompt_context()}
            ],
            temperature=0.7
        )
        prompt = response.choices[0].message.content
        return prompt
    except Exception as e:
        print(f"❌ LLM 出错: {e}")
        return "Error generating prompt"
    
def refine_prompt(original_prompt: str, user_feedback: str) -> str:
    """
    输入：原来的提示词 + 用户修改意见
    输出：修改后的新提示词
    """
    client = OpenAI(
        api_key=os.getenv("OPENAI_API_KEY"),
        base_url="https://api.siliconflow.cn/v1"
    )

    system_prompt = """
    你是一个精通 Stable Diffusion 的提示词优化师。
    用户会给你一段【原始 Prompt】和一个【修改意见】。
    请根据修改意见调整原始 Prompt。
    
    规则：
    1. 保留原始 Prompt 中的核心产品描述。
    2. 根据意见修改光影、背景或风格关键词。
    3. 直接输出修改后的英文 Prompt，不要解释。
    """
    
    user_content = f"原始 Prompt: {original_prompt}\n修改意见: {user_feedback}"

    try:
        response = client.chat.completions.create(
            model="deepseek-ai/DeepSeek-V3",
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_content}
            ],
            temperature=0.7
        )
        return response.choices[0].message.content
    except Exception as e:
        print(f"❌ 修改失败: {e}")
        return original_prompt