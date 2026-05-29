"""
PYTHONPATH=src python -m pytest tests/test_interpreter.py -v
"""

import pytest
from interpreter import run_source, RuntimeError_


# ── Вспомогательные функции ────────────────────────────────────────────────────

def run(src: str, inputs: list[str] | None = None) -> dict:
    """Запускает программу и возвращает финальное окружение переменных."""
    inp_iter = iter(inputs or [])
    return run_source(src, inp=lambda: next(inp_iter))


def run_out(src: str, inputs: list[str] | None = None, capsys=None) -> list[str]:
    """Запускает программу и возвращает список строк, выведенных output()."""
    run(src, inputs)
    captured = capsys.readouterr()
    return captured.out.splitlines()


# ── Числа: базовая арифметика ──────────────────────────────────────────────────

def test_assign_num():
    env = run('x = 42;')
    assert env['x'] == 42

def test_assign_float():
    env = run('x = 3.14;')
    assert abs(env['x'] - 3.14) < 1e-9

def test_arithmetic():
    env = run('x = 2 + 3 * 4;')
    assert env['x'] == 14

def test_parens():
    env = run('x = (2 + 3) * 4;')
    assert env['x'] == 20

def test_subtraction_chain():
    env = run('x = 10 - 3 - 2;')
    assert env['x'] == 5

def test_division():
    env = run('x = 7 / 2;')
    assert env['x'] == 3.5


# ── Числа: ввод/вывод ─────────────────────────────────────────────────────────

def test_input_num(capsys):
    out = run_out('input(x); output(x);', ['99'], capsys)
    assert out == ['99']

def test_input_float(capsys):
    out = run_out('input(x); output(x);', ['2.5'], capsys)
    assert out == ['2.5']

def test_output_expr(capsys):
    out = run_out('output(3 + 4);', capsys=capsys)
    assert out == ['7']


# ── Массивы ────────────────────────────────────────────────────────────────────

def test_array_write_read():
    env = run('arr[0] = 10; arr[1] = 20; x = arr[0] + arr[1];')
    assert env['x'] == 30

def test_array_input():
    env = run('i = 0; input(arr[i]); x = arr[0];', ['55'])
    assert env['x'] == 55


# ── Условный оператор ──────────────────────────────────────────────────────────

def test_if_taken():
    env = run('x = 0; if (1 > 0) then x = 1; end')
    assert env['x'] == 1

def test_if_not_taken():
    env = run('x = 0; if (1 > 2) then x = 1; end')
    assert env['x'] == 0

def test_if_else_taken():
    env = run('x = 0; if (1 < 2) then x = 10; else x = 20; end')
    assert env['x'] == 10

def test_if_else_not_taken():
    env = run('x = 0; if (1 > 2) then x = 10; else x = 20; end')
    assert env['x'] == 20

@pytest.mark.parametrize('op, a, b, expected', [
    ('<',  1, 2, 1),  ('<',  2, 2, 0),
    ('<=', 2, 2, 1),  ('<=', 3, 2, 0),
    ('>',  3, 2, 1),  ('>',  2, 2, 0),
    ('>=', 2, 2, 1),  ('>=', 1, 2, 0),
    ('==', 2, 2, 1),  ('==', 1, 2, 0),
    ('!=', 1, 2, 1),  ('!=', 2, 2, 0),
])
def test_relops(op, a, b, expected):
    env = run(f'x = 0; if ({a} {op} {b}) then x = 1; end')
    assert env['x'] == expected


# ── Цикл while ─────────────────────────────────────────────────────────────────

def test_while_sum():
    """Суммирует 1+2+…+10 = 55."""
    env = run('''
        s = 0;
        i = 1;
        while (i <= 10) do
            s = s + i;
            i = i + 1;
        end
    ''')
    assert env['s'] == 55

def test_while_zero_iterations():
    env = run('x = 7; while (x > 10) do x = x + 1; end')
    assert env['x'] == 7


# ── Строки: присваивание и вывод ───────────────────────────────────────────────

def test_str_assign():
    env = run('s = "hello";')
    assert env['s'] == 'hello'

def test_str_output(capsys):
    out = run_out('output("world");', capsys=capsys)
    assert out == ['world']

def test_str_assign_output(capsys):
    out = run_out('s = "foo"; output(s);', capsys=capsys)
    assert out == ['foo']

def test_str_empty(capsys):
    out = run_out('output("");', capsys=capsys)
    assert out == ['']


# ── Строки: конкатенация ────────────────────────────────────────────────────────

def test_str_concat(capsys):
    out = run_out('s = "hello" + " world"; output(s);', capsys=capsys)
    assert out == ['hello world']

def test_str_concat_vars(capsys):
    out = run_out('a = "foo"; b = "bar"; c = a + b; output(c);', capsys=capsys)
    assert out == ['foobar']

def test_str_concat_num(capsys):
    """Строка + число → конкатенация строк."""
    out = run_out('output("val=" + 42);', capsys=capsys)
    assert out == ['val=42']

def test_str_multi_concat(capsys):
    out = run_out('output("a" + "b" + "c");', capsys=capsys)
    assert out == ['abc']


# ── Строки: сравнение ──────────────────────────────────────────────────────────

def test_str_eq_true():
    env = run('x = 0; if ("abc" == "abc") then x = 1; end')
    assert env['x'] == 1

def test_str_eq_false():
    env = run('x = 0; if ("abc" == "xyz") then x = 1; end')
    assert env['x'] == 0

def test_str_ne_true():
    env = run('x = 0; if ("abc" != "xyz") then x = 1; end')
    assert env['x'] == 1

def test_str_ne_false():
    env = run('x = 0; if ("abc" != "abc") then x = 1; end')
    assert env['x'] == 0

def test_str_lt():
    """Лексикографическое сравнение: "apple" < "banana"."""
    env = run('x = 0; if ("apple" < "banana") then x = 1; end')
    assert env['x'] == 1

def test_str_compare_var(capsys):
    out = run_out('''
        s = "hello";
        if (s == "hello") then output("yes"); else output("no"); end
    ''', capsys=capsys)
    assert out == ['yes']


# ── Строки: ввод ───────────────────────────────────────────────────────────────

def test_str_input(capsys):
    out = run_out('input(s); output(s);', ['test_value'], capsys)
    assert out == ['test_value']

def test_str_input_concat(capsys):
    out = run_out('input(s); output("Hello, " + s + "!");', ['World'], capsys)
    assert out == ['Hello, World!']

def test_str_input_compare():
    env = run('input(s); x = 0; if (s == "yes") then x = 1; end', ['yes'])
    assert env['x'] == 1


# ── Строки: while с условием ───────────────────────────────────────────────────

def test_str_while(capsys):
    """Ждёт, пока не введут "stop"."""
    out = run_out('''
        s = "";
        cnt = 0;
        while (s != "stop") do
            input(s);
            cnt = cnt + 1;
        end
        output(cnt);
    ''', ['go', 'go', 'stop'], capsys)
    assert out == ['3']


# ── сортировка пузырьком ──────────────────────────────────────

BUBBLE_SORT = '''
    arr[0] = 64;
    arr[1] = 34;
    arr[2] = 25;
    arr[3] = 12;
    arr[4] = 22;
    n = 5;
    i = 0;
    while (i < n - 1) do
        j = 0;
        while (j < n - i - 1) do
            k = j + 1;
            if (arr[j] > arr[k]) then
                tmp = arr[j];
                arr[j] = arr[k];
                arr[k] = tmp;
            end
            j = j + 1;
        end
        i = i + 1;
    end
    output(arr[0]);
    output(arr[1]);
    output(arr[2]);
    output(arr[3]);
    output(arr[4]);
'''

def test_bubble_sort(capsys):
    out = run_out(BUBBLE_SORT, capsys=capsys)
    assert out == ['12', '22', '25', '34', '64']

def test_bubble_sort_with_input(capsys):
    """Сортировка массива, введённого пользователем."""
    src = '''
        n = 4;
        i = 0;
        while (i < n) do
            input(arr[i]);
            i = i + 1;
        end
        i = 0;
        while (i < n - 1) do
            j = 0;
            while (j < n - i - 1) do
                k = j + 1;
                if (arr[j] > arr[k]) then
                    tmp = arr[j];
                    arr[j] = arr[k];
                    arr[k] = tmp;
                end
                j = j + 1;
            end
            i = i + 1;
        end
        i = 0;
        while (i < n) do
            output(arr[i]);
            i = i + 1;
        end
    '''
    out = run_out(src, ['8', '3', '7', '1'], capsys)
    assert out == ['1', '3', '7', '8']
