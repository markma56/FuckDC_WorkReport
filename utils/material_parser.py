# -*- coding: utf-8 -*-
# utils/material_parser.py
import os
import logging
from typing import List
import concurrent.futures
import subprocess
import tempfile
import fitz  # PyMuPDF
from docx import Document
from pptx import Presentation

logger = logging.getLogger("MaterialParser")


# 【优化点】将具体解析逻辑移到模块级别，方便多进程无序列化障碍地调用
def _parse_txt(file_path: str) -> str:
    with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
        return f.read()


def _parse_pdf(file_path: str) -> str:
    text_content = []
    with fitz.open(file_path) as doc:
        for page in doc:
            text_content.append(page.get_text("text"))
    return "\n".join(text_content)


def _parse_docx(file_path: str) -> str:
    doc = Document(file_path)
    content = [para.text.strip() for para in doc.paragraphs if para.text.strip()]
    for table in doc.tables:
        for row in table.rows:
            row_data = [cell.text.strip().replace('\n', ' ') for cell in row.cells if cell.text.strip()]
            if row_data:
                content.append(" | ".join(row_data))
    return "\n".join(content)


def _parse_pptx(file_path: str) -> str:
    prs = Presentation(file_path)
    content = []
    for i, slide in enumerate(prs.slides):
        slide_text = [shape.text.strip() for shape in slide.shapes if
                      hasattr(shape, "has_text_frame") and shape.has_text_frame]
        if slide_text:
            content.append(f"[第{i + 1}页] " + " ".join(slide_text))
    return "\n".join(content)


def parse_single_file(file_path: str) -> str:
    """包装函数：分发给子进程"""
    ext = os.path.splitext(file_path)[1].lower()
    try:
        if ext in ['.txt', '.md', '.c', '.h', '.py']:
            text = _parse_txt(file_path)
        elif ext == '.pdf':
            text = _parse_pdf(file_path)
        elif ext == '.doc':
            text = _parse_old_doc_linux(file_path)
        elif ext == '.docx':
            text = _parse_docx(file_path)
        elif ext == '.pptx':
            text = _parse_pptx(file_path)
        else:
            return ""

        if text.strip():
            return f"\n\n--- [来源文件: {os.path.basename(file_path)}] ---\n{text.strip()}"
    except Exception as e:
        logger.error(f"解析文件 {file_path} 失败: {str(e)}")
    return ""

def _parse_old_doc_linux(file_path: str) -> str:
    """使用 LibreOffice 将 doc 转换为 txt"""
    temp_dir = tempfile.mkdtemp()
    try:
        # 调用 libreoffice 无头模式转换文档
        cmd = ['libreoffice', '--headless', '--convert-to', 'txt:Text', file_path, '--outdir', temp_dir]
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

        # 获取转换后的 txt 文件名
        base_name = os.path.splitext(os.path.basename(file_path))[0]
        txt_path = os.path.join(temp_dir, f"{base_name}.txt")

        if os.path.exists(txt_path):
            return _parse_txt(txt_path)
        return ""
    except Exception as e:
        logger.error(f"LibreOffice 转换 .doc 失败: {e}")
        return ""
    finally:
        # 清理临时文件
        for f in os.listdir(temp_dir):
            os.remove(os.path.join(temp_dir, f))
        os.rmdir(temp_dir)



class MaterialParser:
    def __init__(self, materials_dir: str):
        self.materials_dir = materials_dir

    def parse_all(self) -> str:
        if not os.path.exists(self.materials_dir):
            logger.warning(f"资料目录不存在: {self.materials_dir}")
            return ""

        files_to_parse = []
        for root, _, files in os.walk(self.materials_dir):
            for file in files:
                ext = os.path.splitext(file)[1].lower()
                if ext in ['.txt', '.md', '.pdf', '.docx', '.pptx', '.h', '.c', '.py','.doc']:
                    files_to_parse.append(os.path.join(root, file))

        all_text_blocks = []
        # 【核心优化】使用进程池加速 CPU 密集型解析，最大化利用多核
        max_workers = min(os.cpu_count() or 4, len(files_to_parse) if files_to_parse else 1)
        logger.info(f"启动 {max_workers} 个进程解析 {len(files_to_parse)} 份实验资料...")

        with concurrent.futures.ProcessPoolExecutor(max_workers=max_workers) as executor:
            results = executor.map(parse_single_file, files_to_parse)
            for res in results:
                if res:
                    all_text_blocks.append(res)

        return "\n".join(all_text_blocks)


if __name__ == "__main__":
    print(MaterialParser("../data/materials").parse_all())
