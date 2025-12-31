# init_data.py
from core.database import init_db, SessionLocal, ProductModel

def seed_data():
    init_db() # 建表
    
    db = SessionLocal()
    
    # 检查是不是已经有数据了，防止重复添加
    if db.query(ProductModel).count() > 0:
        print("⚠️ 数据库里已经有数据了，跳过初始化。")
        return

    # 插入你的真实数据
    products = [
        ProductModel(name="极光运动跑鞋", category="鞋类", features="夜光,气垫,透气", target_audience="夜跑爱好者"),
        ProductModel(name="复古机械键盘", category="数码", features="打字机手感,蓝牙,极简", target_audience="程序员"),
        ProductModel(name="奢华猫粮罐头", category="宠物", features="三文鱼,无谷,高蛋白", target_audience="养猫人群"),
        ProductModel(name="赛博朋克墨镜", category="配饰", features="LED发光,未来感,防紫外线", target_audience="极客"),
    ]
    
    db.add_all(products)
    db.commit()
    print("✅ 初始数据写入成功！")

if __name__ == "__main__":
    seed_data()