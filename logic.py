"""Правила учебного приложения. Только вымышленные задачи."""
import json
import os
from pathlib import Path
import uuid

def normalize_title(value):
    if not isinstance(value,str):raise ValueError('Введите название дела.')
    title=value.strip()
    if not 3 <= len(title) <= 60:
        raise ValueError('Название должно содержать от 3 до 60 символов.')
    return title

def summary(tasks):
    done=sum(1 for task in tasks if task['done'])
    return {'total':len(tasks),'active':len(tasks)-done,'done':done}

def load_tasks(path):
    path=Path(path)
    if not path.exists():return []
    try:data=json.loads(path.read_text(encoding='utf-8'))
    except json.JSONDecodeError as e:raise ValueError(f'Файл данных повреждён ({e}). Сохраните оригинал и проверьте копию.') from e
    if not isinstance(data,dict) or data.get('schema')!=1 or not isinstance(data.get('tasks'),list):
        raise ValueError('Файл данных имеет другой формат. Сохраните оригинал и проверьте копию.')
    tasks=data['tasks']
    for task in tasks:
        if not isinstance(task,dict) or set(task)!={'id','title','done'} or not isinstance(task['id'],str) or not isinstance(task['title'],str) or not isinstance(task['done'],bool):
            raise ValueError('Файл данных повреждён. Не заменяйте его пустым списком.')
    return tasks

def save_tasks(path,tasks):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    temp=path.with_suffix('.tmp')
    with temp.open('w',encoding='utf-8') as f:
        json.dump({'schema':1,'tasks':tasks},f,ensure_ascii=False,indent=2)
        f.flush();os.fsync(f.fileno())
    temp.replace(path)

def add_task(tasks,title):
    task={'id':uuid.uuid4().hex,'title':normalize_title(title),'done':False}
    tasks.append(task)
    return task

def toggle_task(tasks,task_id):
    for task in tasks:
        if task['id']==task_id:
            task['done']=not task['done'];return task
    raise KeyError('Дело не найдено.')
