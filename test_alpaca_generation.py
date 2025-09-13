#!/usr/bin/env python3
"""
测试Alpaca生成功能 - 创建一个小的测试问题然后生成Alpaca格式
"""

import os
import sys
import asyncio
import json
from pathlib import Path

# 添加src路径到Python路径
sys.path.insert(0, str(Path(__file__).parent))

async def test_alpaca_generation():
    """测试Alpaca生成流程"""
    
    print("🧪 开始测试Alpaca生成流程...")
    
    # 创建测试问题文件
    test_questions = [
        {
            "id": "test_001",
            "question": "NLRC3缺失如何影响PBMC中的细胞因子产生？",
            "doc_name": "test_paper",
            "key_concepts": ["NLRC3", "PBMC", "细胞因子"],
            "analysis_type": "机制分析",
            "importance": "high"
        }
    ]
    
    # 确保目录存在
    questions_dir = Path("./questions")
    questions_dir.mkdir(exist_ok=True)
    
    test_file = questions_dir / "test_questions.jsonl"
    
    # 写入测试问题
    with test_file.open("w", encoding="utf-8") as f:
        for q in test_questions:
            f.write(json.dumps(q, ensure_ascii=False) + "\n")
    
    print(f"✅ 创建测试问题文件: {test_file}")
    
    # 创建对应的论文文件
    papers_dir = Path("./papers")
    papers_dir.mkdir(exist_ok=True)
    
    test_paper = papers_dir / "test_paper.txt"
    test_paper.write_text("""
NLRC3在PBMC中的作用机制研究

摘要：
NLRC3作为重要的负调节因子，在外周血单核细胞（PBMC）的免疫调节中发挥关键作用。
研究发现，NLRC3通过抑制PI3K-AKT和NF-κB信号通路来控制炎症反应。
当NLRC3缺失时，PBMC中的促炎细胞因子如IL-1β、IL-6和TNF-α显著升高。

方法：
使用流式细胞术分析PBMC中的细胞因子表达。
通过Western blot检测信号通路蛋白磷酸化水平。

结果：
NLRC3缺失导致PI3K-AKT通路过度激活。
NF-κB信号转导增强，炎症基因转录上调。
IL-1β和TNF-α分泌量比对照组增加2-3倍。

结论：
NLRC3是PBMC中炎症反应的重要负调节因子，其缺失会导致炎症因子过度产生。
""", encoding="utf-8")
    
    print(f"✅ 创建测试论文文件: {test_paper}")
    
    # 运行Alpaca生成
    print("🚀 开始运行Alpaca生成...")
    
    try:
        # 设置环境变量
        os.environ["ALPACA_THINK_LANG"] = "zh"
        os.environ["ALPACA_OUTPUT_LANG"] = "zh"
        
        # 导入Alpaca生成模块
        from tools.generate_alpaca import convert_questions_to_alpaca
        
        # 运行转换
        result = convert_questions_to_alpaca(
            questions_file_path=str(test_file),
            force_regen=True,
            lang="zh"
        )
        
        if result == 0:
            print("✅ Alpaca生成成功!")
            
            # 检查输出文件
            training_dir = Path("./TRANING_DATA")
            if training_dir.exists():
                output_files = list(training_dir.glob("*_alpaca_output.jsonl"))
                if output_files:
                    latest_output = max(output_files, key=lambda p: p.stat().st_mtime)
                    print(f"📄 输出文件: {latest_output}")
                    
                    # 读取并显示第一行
                    with latest_output.open("r", encoding="utf-8") as f:
                        first_line = f.readline().strip()
                        if first_line:
                            try:
                                data = json.loads(first_line)
                                print(f"📋 样例输出:")
                                print(f"   - instruction: {data.get('instruction', '')[:100]}...")
                                print(f"   - output 长度: {len(data.get('output', ''))} 字符")
                                if 'output' in data:
                                    output_preview = data['output'][:200]
                                    print(f"   - output 预览: {output_preview}...")
                            except json.JSONDecodeError as e:
                                print(f"⚠️ 无法解析输出JSON: {e}")
                else:
                    print("⚠️ 未找到输出文件")
        else:
            print(f"❌ Alpaca生成失败，返回码: {result}")
            
    except Exception as e:
        print(f"❌ Alpaca生成异常: {type(e).__name__}: {e}")
        import traceback
        traceback.print_exc()
    
    finally:
        # 清理测试文件
        print("🧹 清理测试文件...")
        try:
            test_file.unlink(missing_ok=True)
            test_paper.unlink(missing_ok=True)
            print("✅ 清理完成")
        except Exception as e:
            print(f"⚠️ 清理失败: {e}")

if __name__ == "__main__":
    asyncio.run(test_alpaca_generation())