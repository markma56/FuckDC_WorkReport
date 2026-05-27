import os
import yaml
import json
from pathlib import Path

SUBJECT_CONFIGS = {
    "嵌入式系统设计": "config-embedded.yaml",
    "计算机网络": "config-network.yaml",
    "数据结构": "config-datastructure.yaml",
    "人工智能": "config-ai.yaml",
}

SUBJECT_PROMPT_DIRS = {
    "嵌入式系统设计": "prompts/embedded",
    "计算机网络": "prompts/network",
    "数据结构": "prompts/datastructure",
    "人工智能": "prompts/ai",
}

PROJECT_ROOT = Path(__file__).resolve().parent.parent


class ConfigManager:
    def __init__(self):
        self.PROJECT_ROOT = PROJECT_ROOT
        self.current_subject = "嵌入式系统设计"
        self._config_data = {}
        self._env_data = {}
        self.load_config()
        self.load_env()

    def get_config_path(self, subject=None):
        name = subject or self.current_subject
        fname = SUBJECT_CONFIGS.get(name)
        if not fname:
            raise ValueError(f"未知科目: {name}")
        return os.path.join(PROJECT_ROOT, fname)

    def load_config(self, subject=None):
        path = self.get_config_path(subject or self.current_subject)
        if os.path.exists(path):
            with open(path, 'r', encoding='utf-8') as f:
                self._config_data = yaml.safe_load(f) or {}
        else:
            self._config_data = {
                'project': {'name': '实验报告Agent', 'max_workers': 10},
                'llm': {'student_perturbation': 0.15},
                'experiment_context': {
                    'subject': self.current_subject,
                    'output_filename_format': '{姓名} {学号} {subject}实验报告'
                },
                'fields': [{"name": "组数", "type": "plain_text"}, {"name": "姓名", "type": "plain_text"},
                            {"name": "姓名2", "type": "plain_text"},
                            {"name": "学号", "type": "plain_text"}, {"name": "学号2", "type": "plain_text"},
                            {"name": "班级", "type": "plain_text"},
                            {"name": "实验名称", "type": "plain_text"}, {"name": "年", "type": "plain_text"},
                            {"name": "月", "type": "plain_text"},
                            {"name": "节", "type": "plain_text"}, {"name": "日", "type": "plain_text"}]
            }
        return self._config_data

    def save_config(self, config_data=None, subject=None):
        data = config_data or self._config_data
        path = self.get_config_path(subject or self.current_subject)
        with open(path, 'w', encoding='utf-8') as f:
            yaml.safe_dump(data, f, allow_unicode=True, sort_keys=False, default_flow_style=False)
        if not config_data:
            self._config_data = data

    @property
    def config(self):
        return self._config_data

    @property
    def experiment_context(self):
        return self._config_data.get('experiment_context', {})

    @property
    def fields(self):
        return self._config_data.get('fields', [])

    @property
    def project_config(self):
        return self._config_data.get('project', {})

    @property
    def llm_config(self):
        return self._config_data.get('llm', {})

    def load_env(self):
        env_path = os.path.join(PROJECT_ROOT, '.env')
        self._env_data = {}
        if os.path.exists(env_path):
            with open(env_path, 'r', encoding='utf-8') as f:
                for line in f:
                    line = line.strip()
                    if not line or line.startswith('#'):
                        continue
                    if '=' in line:
                        k, v = line.split('=', 1)
                        self._env_data[k.strip()] = v.strip()
        return self._env_data

    def save_env(self, env_dict):
        env_path = os.path.join(PROJECT_ROOT, '.env')
        lines = []
        if os.path.exists(env_path):
            with open(env_path, 'r', encoding='utf-8') as f:
                lines = f.readlines()

        written_keys = set()
        new_lines = []
        for line in lines:
            stripped = line.strip()
            if not stripped or stripped.startswith('#'):
                new_lines.append(line)
                continue
            if '=' in stripped:
                k = stripped.split('=', 1)[0].strip()
                if k in env_dict:
                    new_lines.append(f"{k}={env_dict[k]}\n")
                    written_keys.add(k)
                else:
                    new_lines.append(line)
            else:
                new_lines.append(line)

        for k, v in env_dict.items():
            if k not in written_keys:
                new_lines.append(f"{k}={v}\n")

        with open(env_path, 'w', encoding='utf-8') as f:
            f.writelines(new_lines)
        self._env_data.update(env_dict)

    def get_env(self, key, default=None):
        return self._env_data.get(key, default)

    def get_prompt_text(self, field_name):
        prompt_dir = os.path.join(PROJECT_ROOT, SUBJECT_PROMPT_DIRS.get(self.current_subject, 'prompts'))
        filename_map = {
            '思考题': 'questions.txt',
            '实验目的': 'purpose.txt',
            '实验内容': 'content.txt',
            '实验结果': 'result.txt' if self.current_subject == '计算机网络' else 'results.txt',
            '实验分析': 'analysis.txt',
            '知识点': 'knowledge.txt',
            '设计目的与要求': 'purpose.txt',
            '硬件设计': 'hardware.txt',
            '软件设计': 'software.txt',
            '实验总结': 'conclusion.txt',
            '结果分析': 'result.txt',
            '选做': 'questions.txt',
            '代码': 'code.txt',
        }
        fname = filename_map.get(field_name)
        if not fname:
            for field in self.fields:
                if field.get('name') == field_name and field.get('type') == 'ai_generated':
                    pf = field.get('prompt_file', '')
                    fname = os.path.basename(pf)
                    break
        if fname:
            path = os.path.join(prompt_dir, fname)
            if os.path.exists(path):
                with open(path, 'r', encoding='utf-8') as f:
                    return f.read()
        return ""

    def save_prompt_text(self, field_name, text):
        prompt_dir = os.path.join(PROJECT_ROOT, SUBJECT_PROMPT_DIRS.get(self.current_subject, 'prompts'))
        fname = None
        for field in self.fields:
            if field.get('name') == field_name and field.get('type') == 'ai_generated':
                pf = field.get('prompt_file', '')
                fname = os.path.basename(pf)
                break
        if not fname:
            return
        path = os.path.join(prompt_dir, fname)
        os.makedirs(prompt_dir, exist_ok=True)
        with open(path, 'w', encoding='utf-8') as f:
            f.write(text)

    def get_student_list_path(self):
        path = self.project_config.get('student_list', '')
        if not path:
            default = os.path.join(PROJECT_ROOT, '普通名单.json')
            return default if os.path.exists(default) else ''
        if os.path.isabs(path):
            return path
        return os.path.join(PROJECT_ROOT, path)

    def load_student_list(self):
        path = self.get_student_list_path()
        if os.path.exists(path):
            with open(path, 'r', encoding='utf-8') as f:
                return json.load(f)
        return []

    def save_student_list(self, students):
        path = self.get_student_list_path()
        with open(path, 'w', encoding='utf-8') as f:
            json.dump(students, f, ensure_ascii=False, indent=2)

    def get_template_path(self):
        path = self.project_config.get('template_file', '')
        if not path:
            for f in ['嵌入式系统设计模板.docx', '计算机网络模板.docx', '数据结构.docx']:
                p = os.path.join(PROJECT_ROOT, 'data', 'template', f)
                if os.path.exists(p):
                    return p
            return ""
        if os.path.isabs(path):
            return path
        return os.path.join(PROJECT_ROOT, 'data', 'template', path)

    def switch_subject(self, subject):
        self.current_subject = subject
        self.load_config()

    def get_subjects(self):
        return list(SUBJECT_CONFIGS.keys())

    def get_materials_dir(self):
        return os.path.join(PROJECT_ROOT, 'data', 'materials')

    def get_output_dir(self):
        return os.path.join(PROJECT_ROOT, 'output', 'final')

    def get_template_dir(self):
        return os.path.join(PROJECT_ROOT, 'data', 'template')

    @fields.setter
    def fields(self, value):
        self._fields = value
