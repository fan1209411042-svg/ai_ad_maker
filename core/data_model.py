# core/data_model.py
from pydantic import BaseModel
from typing import Optional

class Product(BaseModel):
    id: str
    name: str          # 产品名，如 "复古跑鞋"
    category: str      # 品类，如 "鞋类"
    features: list[str] # 卖点，如 ["透气", "增高", "红色"]
    target_audience: str # 目标人群，如 "年轻大学生"
    
    # 这是一个把对象转成文本的便捷方法，方便发给 LLM
    def to_prompt_context(self):
        return f"""
        Product Name: {self.name}
        Category: {self.category}
        Key Features: {', '.join(self.features)}
        Target Audience: {self.target_audience}
        """