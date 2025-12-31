import os
import requests
import time
from io import BytesIO
from PIL import Image
import replicate  # 👈 必须确保安装了 pip install replicate

# === 辅助工具 ===
def download_image(url):
    """把网上的图片下载到本地"""
    if not os.path.exists("output"):
        os.makedirs("output")
    
    # 简单的防止文件名冲突
    file_name = f"output/gen_{int(time.time())}.jpg"
    
    try:
        response = requests.get(url)
        if response.status_code == 200:
            with open(file_name, 'wb') as handler:
                handler.write(response.content)
            return os.path.abspath(file_name)
        else:
            print(f"❌ 下载图片失败: {url}")
            return None
    except Exception as e:
        print(f"❌ 下载出错: {e}")
        return None

# === 1. 文生图 (保持使用 SiliconFlow FLUX，便宜又快) ===
def generate_image_from_prompt(prompt: str) -> str:
    print(f"\n🎨 [文生图] FLUX 正在绘制: {prompt[:30]}...")
    
    api_key = os.getenv("OPENAI_API_KEY")
    url = "https://api.siliconflow.cn/v1/images/generations"

    payload = {
        "model": "black-forest-labs/FLUX.1-schnell", 
        "prompt": prompt,
        "image_size": "1024x1024",
        "num_inference_steps": 4
    }
    
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json"
    }

    try:
        response = requests.post(url, json=payload, headers=headers)
        if response.status_code == 200:
            data = response.json()
            image_url = data['data'][0]['url']
            print("✅ 图片生成成功！正在下载...")
            return download_image(image_url)
        else:
            print(f"❌ 生图失败 (状态码 {response.status_code}): {response.text}")
            return None
    except Exception as e:
        print(f"❌ 请求出错: {e}")
        return None

# === 2. 真实的局部重绘 (Inpainting - 使用 Replicate) ===
def generate_inpainting(original_image_path: str, mask_image_data, prompt: str) -> str:
    """
    输入：原图路径、前端传来的Mask数据、提示词
    输出：修改后的图片路径
    """
    print(f"\n🖌️ [Inpainting] 正在调用 Replicate 进行真实修复: {prompt}...")
    
    # 检查 Key 是否存在
    if not os.getenv("REPLICATE_API_TOKEN"):
        print("❌ 错误: 未配置 REPLICATE_API_TOKEN")
        raise ValueError("请在 .env 文件中配置 REPLICATE_API_TOKEN")

    # 1. 准备原图 (Image Object)
    image = Image.open(original_image_path).convert("RGB")
    
    # 2. 准备 Mask (前端传来的 canvas 数据是 RGBA)
    # 逻辑：前端涂抹是半透明橙色 -> 转为 RGBA -> 提取 Alpha 通道 -> 变成黑白图 (白=修, 黑=保)
    mask_rgba = Image.fromarray(mask_image_data.astype("uint8"), mode="RGBA")
    mask = mask_rgba.split()[-1].point(lambda p: 255 if p > 0 else 0)
    
    # 3. 转为二进制流 (Replicate 需要文件流)
    img_buffer = BytesIO()
    image.save(img_buffer, format="PNG")
    img_buffer.seek(0)
    
    mask_buffer = BytesIO()
    mask.save(mask_buffer, format="PNG")
    mask_buffer.seek(0)

   # ... 前面的代码不变 ...

    # 4. 调用模型 
    # ⚠️ 修改点：切换到 FLUX-Fill-Dev (效果更好，且兼容性更强)
    try:
        output = replicate.run(
            "black-forest-labs/flux-fill-dev", # 直接使用模型名，自动调取最新版
            input={
                "image": img_buffer,
                "mask": mask_buffer,
                "prompt": prompt,
                "guidance": 30,      # FLUX 专用的引导系数
                "num_inference_steps": 50, # 步数越多越细致
                "output_format": "jpg",
                "output_quality": 90
            }
        )
        
        # Replicate 返回的结果通常是一个 URL 列表 (FLUX Fill 返回的是 FileOutput 对象)
        # 我们统一转成字符串处理
        if isinstance(output, list):
            new_image_url = str(output[0])
        else:
            new_image_url = str(output)
            
        print(f"✅ 重绘成功！URL: {new_image_url}")
        return download_image(new_image_url)
        
    except Exception as e:
        print(f"❌ Inpainting API 调用失败: {e}")
        # 如果 FLUX Fill 失败（可能是因为它是 Dev 版有时候人多排队），
        # 我们可以回退到 SDXL Inpainting (备用方案)
        print("⚠️ 尝试使用备用模型 (SDXL)...")
        try:
            # 这是一个绝对稳定的 SDXL 版本 ID
            output = replicate.run(
                "stability-ai/stable-diffusion-inpainting:95b7223104132402a9ae91cc677285bc5eb997834bd2349fa486f53910fd68b3",
                input={
                    "prompt": prompt,
                    "image": img_buffer,
                    "mask": mask_buffer,
                    "num_inference_steps": 20,
                    "guidance_scale": 7.5
                }
            )
            new_image_url = str(output[0])
            return download_image(new_image_url)
        except Exception as e2:
            print(f"❌ 备用模型也失败了: {e2}")
            raise e2
        
# core/image_engine.py 的末尾追加

from rembg import remove # 引入抠图库

def process_uploaded_product(uploaded_file):
    """
    输入：用户上传的文件
    输出：
    1. composited_image: 合成后的图 (产品居中，背景为灰色，用于给 AI 参考)
    2. mask_image: 蒙版 (白色=背景/要改的地方, 黑色=产品/要保留的地方)
    """
    print("✂️ 正在进行自动抠图...")
    
    # 1. 读取并抠图 (得到 RGBA 透明底图)
    input_img = Image.open(uploaded_file).convert("RGBA")
    cutout = remove(input_img) 
    
    # 2. 创建一个正方形画布 (1024x1024)
    canvas_size = (1024, 1024)
    
    # 创建 "原图画布" (底色可以是 50% 灰，方便 AI 理解光影，或者直接用噪点)
    # 这里我们用白色底，防止 AI 把透明区域当成黑色
    composited_image = Image.new("RGB", canvas_size, (128, 128, 128)) 
    
    # 创建 "蒙版画布" (初始全白 = 全部要重画)
    mask_image = Image.new("L", canvas_size, 255) 
    
    # 3. 计算缩放比例 (把产品缩放到画布的 70% 大小，居中)
    # 保持长宽比
    ratio = min(canvas_size[0] * 0.7 / cutout.width, canvas_size[1] * 0.7 / cutout.height)
    new_size = (int(cutout.width * ratio), int(cutout.height * ratio))
    cutout_resized = cutout.resize(new_size, Image.Resampling.LANCZOS)
    
    # 计算居中位置
    pos_x = (canvas_size[0] - new_size[0]) // 2
    pos_y = (canvas_size[1] - new_size[1]) // 2 + 50 # 稍微往下沉一点点，视觉更好
    
    # 4. 粘贴产品
    # PASTE 注意：第三个参数是 mask，利用透明通道进行融合
    composited_image.paste(cutout_resized, (pos_x, pos_y), cutout_resized)
    
    # 5. 生成蒙版 (关键步骤！)
    # 我们需要：产品区域 = 黑色 (0, 不动)，背景区域 = 白色 (255, 重画)
    # 提取 Alpha 通道
    alpha = cutout_resized.split()[3]
    
    # 创建一个黑色的产品形状
    product_shape = Image.new("L", new_size, 0)
    product_shape.paste(alpha, (0, 0)) # 这里其实不对，直接用 alpha 即可
    
    # 在全白的 mask 上，把产品区域贴成黑色
    # 逻辑：Invert Alpha。Alpha 255(实体) -> Mask 0(黑)。Alpha 0(透明) -> Mask 255(白)
    # 我们可以简单地遍历：
    product_mask = Image.new("L", canvas_size, 255) # 默认全白
    product_mask.paste(Image.new("L", new_size, 0), (pos_x, pos_y), cutout_resized) # 把产品贴成黑的
    
    return composited_image, product_mask

def generate_background(uploaded_file, prompt: str) -> str:
    """
    商业摄影核心功能：上传产品 -> 自动换背景
    """
    # 1. 预处理：抠图 + 自动生成蒙版
    comp_img, mask_img = process_uploaded_product(uploaded_file)
    
    # 2. 转换数据格式给 Replicate
    img_buffer = BytesIO()
    comp_img.save(img_buffer, format="PNG")
    img_buffer.seek(0)
    
    mask_buffer = BytesIO()
    mask_img.save(mask_buffer, format="PNG")
    mask_buffer.seek(0)
    
    print(f"📸 [换背景] 正在调用 AI 生成背景: {prompt}...")
    
    # 3. 调用 Inpainting 模型 (SDXL)
    # 这里一定要用 SDXL Inpainting，不要用 Flux Fill (除非你充钱了)
    # 这里的技巧是：Mask 是白色的背景，AI 会填满背景，保留黑色的产品
    try:
        # 使用 SDXL Inpainting
        output = replicate.run(
            "stability-ai/stable-diffusion-inpainting:95b7223104132402a9ae91cc677285bc5eb997834bd2349fa486f53910fd68b3",
            input={
                "prompt": prompt,
                "image": img_buffer,
                "mask": mask_buffer, # 自动生成的蒙版
                "scheduler": "K_EULER_ANCESTRAL",
                "num_inference_steps": 30,
                "guidance_scale": 15, # 提高对 Prompt 的遵循度
                "negative_prompt": "floating, bad quality, distorted, blurry, watermark", # 负向提示词
                "strength": 0.99 # 重绘强度
            }
        )
        
        if isinstance(output, list):
            new_image_url = str(output[0])
        else:
            new_image_url = str(output)
            
        print(f"✅ 场景生成成功！URL: {new_image_url}")
        return download_image(new_image_url)

    except Exception as e:
        print(f"❌ 换背景失败: {e}")
        raise e