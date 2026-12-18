"""Анонимный mmap под именами модуля `mmap` для `плитки.py`. На Windows флагов MAP_SHARED и MAP_PRIVATE нет: там они
только принимаются, а память — своя у процесса (общей без ветвления не нужно). Отдельно от `плитки.py`, чтобы её код
остался как у автора: он входит в хеш физики таблиц (`калибровка.хеш_физики`), строки import — нет."""
import mmap as _м

if hasattr(_м, 'MAP_SHARED'):
    mmap, MAP_SHARED, MAP_PRIVATE = _м.mmap, _м.MAP_SHARED, _м.MAP_PRIVATE
else:
    MAP_SHARED, MAP_PRIVATE = 1, 2

    def mmap(fd, n, flags=MAP_SHARED):
        return _м.mmap(fd, n)
