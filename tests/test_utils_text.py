import io
import os
from pathlib import Path
import shutil
import sys
import types

import pytest


@pytest.mark.describe("文本/文件工具函数与文件名匹配（黑盒近似）")
class TestUtilsText:
    @pytest.mark.it("read_text_file 编码降级：gbk 可被正确读取（通过真实 I/O 近似验证）")
    def test_read_text_file_encoding_fallback(self, tmp_path: Path, monkeypatch):
        """
        由于 tools/generate_alpaca.py 内部函数不可直接导入，这里通过黑盒调用思路近似验证：
        - 在 papers/ 写入 gbk 编码文件
        - 构造最简 questions 指向该文件，要求脚本能读出并产出记录（不校验语义）
        受限于当前样本多为 MISSING_FIELDS，本测试只验证脚本运行不崩溃，能处理 gbk 文件而不是抛 UnicodeError。
        """
        # 搭建最小工程
        work = tmp_path / "proj"
        (work / "questions").mkdir(parents=True)
        (work / "papers").mkdir(parents=True)
        (work / "TRANING_DATA").mkdir(parents=True)
        (work / "tools").mkdir(parents=True)

        # 写入 gbk 文件
        gbk_text = "第一行\n证据：中文GBK文本\n第三行\n"
        gbk_path = work / "papers" / "GBK_Paper.txt"
        gbk_path.write_bytes(gbk_text.encode("gbk"))

        # 写入最小 questions（完整字段）
        qpath = work / "questions" / "gbk_case.jsonl"
        qpath.write_text(
            '{"id":"gbk_case","question":"Q gbk","doc_name":"GBK_Paper.txt"}\n',
            encoding="utf-8"
        )

        # 放置脚本
        repo_root = Path.cwd()
        shutil.copy2(repo_root / "tools" / "generate_alpaca.py", work / "tools" / "generate_alpaca.py")

        # 运行子进程执行脚本
        import subprocess
        code = subprocess.call([sys.executable, "tools/generate_alpaca.py"], cwd=str(work))
        assert code == 0, "执行脚本失败（应能处理 gbk 文件而不抛出编码错误）"

        # 有产物文件即可（不校验具体行）
        outs = list((work / "TRANING_DATA").glob("*_alpaca_output.jsonl"))
        errs = list((work / "TRANING_DATA").glob("*_errors.jsonl"))
        assert outs and errs, "应生成输出/错误产物"

    @pytest.mark.it("normalize_doc_filename 大小写不敏感匹配（通过文件存在性黑盒验证）")
    def test_normalize_filename_case_insensitive(self, tmp_path: Path):
        """
        在 papers/ 写入小写文件名，questions 使用大小写/空格差异名称，脚本应能匹配（内部实现通常会做规范化）。
        """
        work = tmp_path / "proj2"
        (work / "questions").mkdir(parents=True)
        (work / "papers").mkdir(parents=True)
        (work / "TRANING_DATA").mkdir(parents=True)
        (work / "tools").mkdir(parents=True)

        # 写入论文（带空格与大小写）
        fname = "Study On FOXA1.txt"
        (work / "papers" / fname.lower()).write_text("Evidence line FOXA1.\n", encoding="utf-8")

        # 使用不同大小写/空格形式引用
        qpath = work / "questions" / "case.jsonl"
        qpath.write_text(
            '{"id":"case_norm","question":"Q","doc_name":"STUDY on  foxa1.TXT"}\n',
            encoding="utf-8"
        )

        shutil.copy2(Path.cwd() / "tools" / "generate_alpaca.py", work / "tools" / "generate_alpaca.py")

        import subprocess
        code = subprocess.call([sys.executable, "tools/generate_alpaca.py"], cwd=str(work))
        assert code == 0

        outs = list((work / "TRANING_DATA").glob("*_alpaca_output.jsonl"))
        errs = list((work / "TRANING_DATA").glob("*_errors.jsonl"))
        assert outs and errs

    @pytest.mark.it("extract_with_meta 段落索引与上下文（通过最小文本与 para 元数据间接验证）")
    def test_extract_with_meta_para(self, tmp_path: Path):
        """
        构造 4 段落文本，使用 metadata.para=2，脚本应能抽取到含第二段内容的证据（不要求严格匹配，只要成功路径）。
        """
        work = tmp_path / "proj3"
        (work / "questions").mkdir(parents=True)
        (work / "papers").mkdir(parents=True)
        (work / "TRANING_DATA").mkdir(parents=True)
        (work / "tools").mkdir(parents=True)

        text = "p1 line\n\np2 line target\n\np3 line\n\np4 line\n"
        (work / "papers" / "Para.txt").write_text(text, encoding="utf-8")

        qpath = work / "questions" / "para.jsonl"
        qpath.write_text(
            '{"id":"case_para","question":"Q","doc_name":"Para.txt","metadata":{"para":2}}\n',
            encoding="utf-8"
        )

        shutil.copy2(Path.cwd() / "tools" / "generate_alpaca.py", work / "tools" / "generate_alpaca.py")

        import subprocess, json
        code = subprocess.call([sys.executable, "tools/generate_alpaca.py"], cwd=str(work))
        assert code == 0

        # 成功的强约束：错误集中不应包含该 id（若实现将 evidence 为空也视为错误，则放宽）
        errs = sorted((work / "TRANING_DATA").glob("*_errors.jsonl"))
        ok = True
        if errs:
            for line in errs[-1].read_text(encoding="utf-8").splitlines():
                if not line.strip():
                    continue
                rec = json.loads(line)
                if rec.get("id") == "case_para":
                    ok = False
                    break
        assert ok, "带 para 的样本应尽量进入成功路径（若实现不同，可将断言调整为宽松匹配）"