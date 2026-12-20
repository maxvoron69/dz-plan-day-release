import json,sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from logic import normalize_title,summary,load_tasks,save_tasks,add_task,toggle_task

class RulesTests(unittest.TestCase):
    def test_normal_title_is_trimmed(self):
        self.assertEqual(normalize_title('  Проверить форму  '),'Проверить форму')
    def test_empty_title_is_rejected(self):
        for value in ['', '   ']:
            with self.assertRaises(ValueError):normalize_title(value)
    def test_outside_length_limits_is_rejected(self):
        for value in ['аб','а'*61,None]:
            with self.subTest(value=type(value).__name__),self.assertRaises(ValueError):normalize_title(value)
    def test_both_length_boundaries_are_allowed(self):
        for size in [3,60]:
            try:value=normalize_title('а'*size)
            except ValueError:self.fail(f'Название длиной {size} должно приниматься.')
            self.assertEqual(value,'а'*size)
    def test_counter_distinguishes_done_and_active(self):
        self.assertEqual(summary([{'done':True},{'done':False},{'done':False}]),{'total':3,'active':2,'done':1})
    def test_tasks_survive_save_and_new_load(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'tasks.json';tasks=[];add_task(tasks,'Сохранить копию');toggle_task(tasks,tasks[0]['id'])
            save_tasks(path,tasks);self.assertEqual(load_tasks(path),tasks)
    def test_first_start_without_file_has_no_tasks(self):
        with tempfile.TemporaryDirectory() as folder:self.assertEqual(load_tasks(Path(folder)/'absent.json'),[])
    def test_corrupt_file_is_not_silently_replaced(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'tasks.json';path.write_text('{broken',encoding='utf-8')
            with self.assertRaises(ValueError):load_tasks(path)
            self.assertEqual(path.read_text(encoding='utf-8'),'{broken')
    def test_toggle_changes_only_selected_task(self):
        tasks=[];one=add_task(tasks,'Первое дело');two=add_task(tasks,'Второе дело');toggle_task(tasks,one['id'])
        self.assertTrue(one['done']);self.assertFalse(two['done'])
        with self.assertRaises(KeyError):toggle_task(tasks,'missing')
if __name__=='__main__':unittest.main()
