# -*- coding: utf-8 -*-
import zipfile
import os
import re
import uuid
from lxml import etree
import shutil
import copy
import mimetypes


class DocxSkill:
    """
    OpenXML 级 Word 处理技能库
    核心理念：把 docx 视作 ZIP，直接解析 document.xml 进行 AST 操作，
    解决 Run(r) 分裂问题，继承段落(p)与文本(r)样式。
    """
    # OpenXML 标准命名空间
    NAMESPACES = {
        'w': 'http://schemas.openxmlformats.org/wordprocessingml/2006/main',
        'a': 'http://schemas.openxmlformats.org/drawingml/2006/main',
        'pic': 'http://schemas.openxmlformats.org/drawingml/2006/picture',
        'r': 'http://schemas.openxmlformats.org/officeDocument/2006/relationships',
        'wp': 'http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing'
    }
    XML_SPACE = '{http://www.w3.org/XML/1998/namespace}space'

    def __init__(self, template_path, temp_dir="data/cache"):
        self.template_path = template_path
        self.temp_dir = temp_dir
        self.instance_id = uuid.uuid4().hex
        self.extract_dir = os.path.join(temp_dir, f"{os.path.basename(template_path)}_{self.instance_id}_extracted")
        self.extract_dir = os.path.join(temp_dir,
                                        os.path.basename(template_path) + "_" + self.instance_id + "_extracted")
        self._unzip_template()
        self.content_types_path = os.path.join(self.extract_dir, '[Content_Types].xml')
        self.content_types_tree = etree.parse(self.content_types_path)
        self.content_types_root = self.content_types_tree.getroot()
        self.rels_xml_path = os.path.join(self.extract_dir, 'word', '_rels', 'document.xml.rels')
        self.rels_tree = etree.parse(self.rels_xml_path)
        self.rels_root = self.rels_tree.getroot()
        self.document_xml_path = os.path.join(self.extract_dir, 'word', 'document.xml')
        self.doc_tree = self.tree  # 保持与 save() 方法一致
        self.doc_root = self.root  # 保持与 replace_image_field 一致

    def replace_image_field(self, field_name, image_path, width_cm=14):
        if not os.path.exists(image_path):
            print(f"警告：图片不存在 {image_path}")
            return

        placeholder = f"【【{field_name}】】"
        img_ext = os.path.splitext(image_path)[1].lower().replace('.', '')
        if not img_ext:
            img_ext = 'png'

        # 1. 拷贝物理图片到 media 目录
        media_dir = os.path.join(self.extract_dir, 'word', 'media')
        os.makedirs(media_dir, exist_ok=True)
        img_filename = f"image_{uuid.uuid4().hex[:8]}.{img_ext}"
        dest_img_path = os.path.join(media_dir, img_filename)
        shutil.copy2(image_path, dest_img_path)

        # 2. 核心避坑：在 [Content_Types].xml 注册扩展名 (防止文档损坏)
        # 检查是否已经注册过这个后缀
        content_type_ns = {'ct': 'http://schemas.openxmlformats.org/package/2006/content-types'}
        existing_exts = self.content_types_root.xpath(f'.//ct:Default[@Extension="{img_ext}"]',
                                                      namespaces=content_type_ns)
        if not existing_exts:
            mime_type = mimetypes.guess_type(image_path)[0] or 'image/png'
            default_node = etree.SubElement(self.content_types_root,
                                            '{http://schemas.openxmlformats.org/package/2006/content-types}Default')
            default_node.set('Extension', img_ext)
            default_node.set('ContentType', mime_type)

        # 3. 在 document.xml.rels 中注册 Relationship 获得 rId
        rId = f"rId{uuid.uuid4().hex[:8]}"
        rel_element = etree.SubElement(self.rels_root,
                                       '{http://schemas.openxmlformats.org/package/2006/relationships}Relationship')
        rel_element.set('Id', rId)
        rel_element.set('Type', 'http://schemas.openxmlformats.org/officeDocument/2006/relationships/image')
        rel_element.set('Target', f'media/{img_filename}')

        # 4. 尺寸转换：Word 底层使用 EMUs (English Metric Units), 1 cm = 360000 EMUs
        width_emu = int(width_cm * 360000)
        height_emu = int(width_emu * 0.75)  # 默认 4:3 比例，更高级做法是读取 PIL.Image 的真实高宽比来计算

        # 5. 生成极其复杂的 DrawingML 树
        docPr_id = str(uuid.uuid4().int % 100000)
        drawing_xml = f"""
        <w:r xmlns:w="{self.NAMESPACES['w']}"
             xmlns:wp="{self.NAMESPACES['wp']}"
             xmlns:a="{self.NAMESPACES['a']}"
             xmlns:pic="{self.NAMESPACES['pic']}"
             xmlns:r="{self.NAMESPACES['r']}">
            <w:drawing>
                <wp:inline distT="0" distB="0" distL="0" distR="0">
                    <wp:extent cx="{width_emu}" cy="{height_emu}"/>
                    <wp:effectExtent l="0" t="0" r="0" b="0"/>
                    <wp:docPr id="{docPr_id}" name="Picture {docPr_id}"/>
                    <wp:cNvGraphicFramePr>
                        <a:graphicFrameLocks noChangeAspect="1"/>
                    </wp:cNvGraphicFramePr>
                    <a:graphic>
                        <a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture">
                            <pic:pic>
                                <pic:nvPicPr>
                                    <pic:cNvPr id="0" name="{img_filename}"/>
                                    <pic:cNvPicPr/>
                                </pic:nvPicPr>
                                <pic:blipFill>
                                    <a:blip r:embed="{rId}"/>
                                    <a:stretch><a:fillRect/></a:stretch>
                                </pic:blipFill>
                                <pic:spPr>
                                    <a:xfrm><a:ext cx="{width_emu}" cy="{height_emu}"/></a:xfrm>
                                    <a:prstGeom prst="rect"><a:avLst/></a:prstGeom>
                                </pic:spPr>
                            </pic:pic>
                        </a:graphicData>
                    </a:graphic>
                </wp:inline>
            </w:drawing>
        </w:r>
        """

        # 6. 定位段落，清理原文本，注入 DrawingML
        paragraphs = self.doc_root.xpath('.//w:p', namespaces=self.NAMESPACES)
        for p_element in paragraphs:
            text = self._consolidate_runs(p_element)
            if placeholder in text:
                # 清除原来的文字 Run
                for r in p_element.xpath('.//w:r', namespaces=self.NAMESPACES):
                    p_element.remove(r)

                # 注入图片 Run
                new_r = etree.fromstring(drawing_xml)
                p_element.append(new_r)
                break  # 假设一个占位符只替换一次

    def _unzip_template(self):
        if os.path.exists(self.extract_dir):
            shutil.rmtree(self.extract_dir)
        os.makedirs(self.extract_dir)
        with zipfile.ZipFile(self.template_path, 'r') as zip_ref:
            zip_ref.extractall(self.extract_dir)
        self.document_xml_path = os.path.join(self.extract_dir, 'word', 'document.xml')
        self.tree = etree.parse(self.document_xml_path)
        self.root = self.tree.getroot()

    def scan_fields(self):
        """
        全文档扫描 【【字段名】】
        为了解决 Run 碎片化问题，我们提取整个 <w:p> (段落) 的文本进行正则匹配
        """
        fields_found = set()
        pattern = re.compile(r'【【(.*?)】】')

        # 遍历所有段落
        for p in self.root.xpath('.//w:p', namespaces=self.NAMESPACES):
            # 提取该段落内所有文本节点的内容并拼接
            texts = p.xpath('.//w:t/text()', namespaces=self.NAMESPACES)
            full_text = "".join(texts)

            matches = pattern.findall(full_text)
            for match in matches:
                fields_found.add(match)

        return list(fields_found)

    def _merge_runs_and_replace(self, p_element, target_field, new_text):
        """
        核心难点：处理 XML 节点替换与样式继承
        (后续步骤我们将在这里实现完整的 XML 节点重构逻辑)
        """
        pass

    def save(self, output_path):
        """将修改后的 XML 树写回，并重新打包为 ZIP(docx)"""
        self.tree.write(self.document_xml_path, encoding='utf-8', xml_declaration=True, standalone="yes")
        self.doc_tree.write(self.rels_xml_path, encoding='utf-8', xml_declaration=True, standalone="yes")
        self.rels_tree.write(self.rels_xml_path, encoding='utf-8', xml_declaration=True, standalone="yes")
        self.content_types_tree.write(self.content_types_path, encoding='utf-8', xml_declaration=True, standalone="yes")

        with zipfile.ZipFile(output_path, 'w', zipfile.ZIP_DEFLATED) as docx:
            for root_dir, dirs, files in os.walk(self.extract_dir):
                for file in files:
                    file_path = os.path.join(root_dir, file)
                    arcname = os.path.relpath(file_path, self.extract_dir)
                    docx.write(file_path, arcname)
        shutil.rmtree(self.extract_dir)

    def _consolidate_runs(self, p_element):
        runs = p_element.xpath('.//w:r', namespaces=self.NAMESPACES)
        if not runs:
            return ""
        full_text = ""
        first_text_element = None
        for r in runs:
            t_elements = r.xpath('.//w:t', namespaces=self.NAMESPACES)
            for t in t_elements:
                if t.text:
                    full_text += t.text
                    if first_text_element is None:
                        first_text_element = t
                    else:
                        t.text = ""
        if first_text_element is not None:
            first_text_element.text = full_text
        return full_text

    def _apply_markdown_paragraph_styles(self, p_element, line, is_code_block, allow_list, safe_to_style):
        return line

    def replace_text_field(self, field_name, new_text, features=None):
        placeholder = f"【【{field_name}】】"
        features = features or {}

        allow_code = features.get('code') == 'enable'
        allow_list = features.get('list') == 'enable'
        allow_image = features.get('image') == 'enable'

        target_p = None
        for p in self.root.xpath('.//w:p', namespaces=self.NAMESPACES):
            texts = p.xpath('.//w:t/text()', namespaces=self.NAMESPACES)
            if placeholder in "".join(texts):
                target_p = p
                break

        if target_p is None:
            return

        t_nodes = target_p.xpath('.//w:t', namespaces=self.NAMESPACES)
        text_list = [t.text if t.text else "" for t in t_nodes]
        full_text = "".join(text_list)

        # ==========================================
        # 🟢 核心防御：AST 污染探针
        # ==========================================
        # 检查当前这段文字里，除了自己，是否还有别的【【占位符】】？
        other_placeholders = re.findall(r'【【.*?】】', full_text)
        # 如果长度 <= 1，说明本段落只有当前这一个占位符，可以安全地施加底纹/颜色
        # 如果长度 > 1，说明后续还有其他字段挤在这里，强制关闭底纹/颜色，保护邻居！
        safe_to_style = len(other_placeholders) <= 1

        start_idx = full_text.find(placeholder)
        end_idx = start_idx + len(placeholder)

        current_len = 0
        start_t_idx, end_t_idx = -1, -1
        start_char_offset, end_char_offset = 0, 0

        for i, text in enumerate(text_list):
            if current_len <= start_idx < current_len + len(text):
                start_t_idx = i
                start_char_offset = start_idx - current_len
            if current_len < end_idx <= current_len + len(text):
                end_t_idx = i
                end_char_offset = end_idx - current_len
            current_len += len(text)

        parent = target_p.getparent()
        index = parent.index(target_p)

        raw_lines = new_text.split('\n')
        lines = []
        is_code_block = False
        code_block_status = []

        for line in raw_lines:
            clean_line = line.strip()
            if clean_line.startswith('```'):
                if allow_code:
                    is_code_block = not is_code_block
                continue

            if not clean_line and not is_code_block:
                continue

            lines.append(line)
            code_block_status.append(is_code_block)

        if not lines:
            lines = [""]
            code_block_status = [False]

        template_p = copy.deepcopy(target_p)
        parent.remove(target_p)

        for i, line in enumerate(lines):
            new_p = copy.deepcopy(template_p)
            current_is_code = code_block_status[i]

            # 透传 safe_to_style 保护锁
            line = self._apply_markdown_paragraph_styles(new_p, line, current_is_code, allow_list, safe_to_style)

            new_t_nodes = new_p.xpath('.//w:t', namespaces=self.NAMESPACES)

            if i == 0:
                prefix_text = new_t_nodes[start_t_idx].text[:start_char_offset] if new_t_nodes[start_t_idx].text else ""
            else:
                for j in range(start_t_idx):
                    new_t_nodes[j].text = ""
                prefix_text = ""

            if i == len(lines) - 1:
                suffix_text = new_t_nodes[end_t_idx].text[end_char_offset:] if new_t_nodes[end_t_idx].text else ""
            else:
                for j in range(end_t_idx + 1, len(new_t_nodes)):
                    new_t_nodes[j].text = ""
                suffix_text = ""

            new_t_nodes[start_t_idx].text = prefix_text + line
            new_t_nodes[start_t_idx].set(self.XML_SPACE, 'preserve')

            if start_t_idx == end_t_idx:
                new_t_nodes[start_t_idx].text += suffix_text
            else:
                new_t_nodes[end_t_idx].text = suffix_text
                for j in range(start_t_idx + 1, end_t_idx):
                    new_t_nodes[j].text = ""

            # 同样需要加上 safe_to_style，防止把同段落的邻居占位符染红！
            if allow_image and "[【此处插入图片" in line and safe_to_style:
                r_node = new_t_nodes[start_t_idx].getparent()
                rPr = r_node.find('.//w:rPr', namespaces=self.NAMESPACES)
                if rPr is None:
                    rPr = etree.Element(f"{{{self.NAMESPACES['w']}}}rPr")
                    r_node.insert(0, rPr)
                color = rPr.find('.//w:color', namespaces=self.NAMESPACES)
                if color is None:
                    color = etree.SubElement(rPr, f"{{{self.NAMESPACES['w']}}}color")

            parent.insert(index, new_p)
            index += 1

    def _get_full_text(self, p_element):
        texts = p_element.xpath('.//w:t/text()', namespaces=self.NAMESPACES)
        return "".join(texts) if texts else ""

# if __name__ == "__main__":
#     skill = DocxSkill("data/计算机网络模板.docx")
#
#     skill.replace_text_field("姓名", "张三")
#     skill.replace_text_field("学号", "2023001")
#     skill.replace_text_field("班级", "计算机网络 2023 班")
#     skill.replace_text_field("评分", "")
#     skill.replace_text_field("实验名称", "")  # 不需要填写
#
#     skill.save("样式测试输出.docx")
