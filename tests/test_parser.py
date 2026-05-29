import pytest
from lexer import LexError
from parser import parse_source, ParseError

# Проверка на строгую типизацию
# Добавить тест на сортировку

# ── Вспомогательная функция ────────────────────────────────────────────────────

def ok(src: str):
    """Парсинг должен завершиться без ошибок."""
    parse_source(src)

def err(src: str) -> LexError | ParseError:
    """Должна подняться LexError или ParseError; возвращает исключение."""
    with pytest.raises((LexError, ParseError)) as exc:
        parse_source(src)
    return exc.value

# ── Пустая программа ───────────────────────────────────────────────────────────

def test_empty():
    ok('')

def test_only_spaces():
    ok('   \n\t  ')

# ── Присваивание ───────────────────────────────────────────────────────────────

def test_assign_num():
    ok('x = 1;')

def test_assign_float():
    ok('x = 3.14;')

def test_assign_id():
    ok('x = y;')

def test_assign_expr():
    ok('x = a + b * 2;')

def test_assign_parens():
    ok('x = (a + b) * c;')

def test_assign_array_read():
    ok('x = arr[i];')

def test_assign_array_write():
    ok('arr[i] = x + 1;')

def test_multiple_assigns():
    ok('x = 1; y = 2; z = x + y;')

# ── Ввод/вывод ─────────────────────────────────────────────────────────────────

def test_input_scalar():
    ok('input(x);')

def test_input_array():
    ok('input(arr[i]);')

def test_output_num():
    ok('output(42);')

def test_output_expr():
    ok('output(x + 1);')

# ── Условный оператор ──────────────────────────────────────────────────────────

def test_if_end():
    ok('if (x < 10) then output(x); end')

def test_if_else_end():
    ok('if (x < 10) then output(x); else output(0); end')

def test_if_empty_body():
    ok('if (x == 0) then end')

def test_if_nested():
    ok('if (x < 10) then if (x > 0) then output(x); end end')

@pytest.mark.parametrize('op', ['<', '>', '<=', '>=', '==', '!='])
def test_if_all_relops(op):
    ok(f'if (x {op} y) then output(x); end')

# ── Цикл ───────────────────────────────────────────────────────────────────────

def test_while():
    ok('while (i < n) do i = i + 1; end')

def test_while_empty_body():
    ok('while (i < n) do end')

def test_while_nested():
    ok('while (i < n) do while (j < m) do x = x + 1; end end')

# ── Смешанные программы ────────────────────────────────────────────────────────

def test_full_program():
    ok('''
    input(n);
    i = 0;
    while (i < n) do
        input(arr[i]);
        i = i + 1;
    end
    output(arr[0]);
    ''')

def test_if_after_while():
    ok('while (i < n) do i = i + 1; end if (i == n) then output(i); end')

# ── Ошибки ─────────────────────────────────────────────────────────────────────

def test_err_missing_semi():
    err('x = 1')

def test_err_assign_no_rhs():
    err('x = ;')

def test_err_if_no_lparen():
    err('if x < 10 then end')

def test_err_if_no_then():
    err('if (x < 10) output(x); end')

def test_err_if_no_end():
    err('if (x < 0) then output(x);')

def test_err_while_no_do():
    err('while (i < n) i = i + 1; end')

def test_err_while_no_end():
    err('while (i < n) do i = i + 1;')

def test_err_unknown_char():
    err('x @ 1;')

def test_err_bare_exclamation():
    err('x = !y;')
