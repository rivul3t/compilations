#!/usr/bin/env python3

import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from lexer import tokenize, LexError
from parser import translate_source, ParseError
from interpreter import run


def _depth(buf: str) -> int:
    """Глубина незакрытых блоков if/while."""
    try:
        d = 0
        for t in tokenize(buf):
            if t.type in ('kw_if', 'kw_while'):
                d += 1
            elif t.type == 'kw_end':
                d -= 1
        return max(d, 0)
    except LexError:
        return 0


def _complete(buf: str) -> bool:
    """True если в буфере есть хотя бы один законченный оператор."""
    s = buf.strip()
    if not s:
        return False
    if _depth(buf) > 0:
        return False
    return s.endswith(';') or s.endswith('end')


def repl():
    env:    dict = {}
    arrays: dict = {}
    buf = ''

    print("Введите 'exit' для выхода.")
    print("Блоки (if/while) вводятся целиком, строка ... ожидает продолжения.\n")

    while True:
        prompt = '... ' if buf.strip() else '>>> '
        try:
            line = input(prompt)
        except (EOFError, KeyboardInterrupt):
            print()
            break

        if not buf.strip() and line.strip() in ('exit', 'quit'):
            break

        buf += line + '\n'

        if not _complete(buf):
            continue

        try:
            ops = translate_source(buf)
            run(ops, _env=env, _arrays=arrays, _source=buf)
        except (LexError, ParseError) as e:
            print(f'[синтаксис] {e}')
        except Exception as e:
            print(f'[ошибка] {e}')

        buf = ''


if __name__ == '__main__':
    repl()
