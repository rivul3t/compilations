# Описание транслятора-интерпретатора

## 1. Список лексем и таблица переходов автомата

### 1.1 Список лексем

| №  | Имя        | Описание                          | Пример     |
|----|------------|-----------------------------------|------------|
| 1  | `id`       | Идентификатор                     | `x`, `arr` |
| 2  | `num`      | Числовая константа (целая/дробная)| `42`, `3.14` |
| 3  | `str`      | Строковый литерал                 | `"hello"`, `""` |
| 4  | `plus`     | Оператор сложения                 | `+`        |
| 5  | `minus`    | Оператор вычитания                | `-`        |
| 6  | `mul`      | Оператор умножения                | `*`        |
| 7  | `div`      | Оператор деления                  | `/`        |
| 8  | `assign`   | Оператор присваивания             | `=`        |
| 9  | `lparen`   | Открывающая круглая скобка        | `(`        |
| 10 | `rparen`   | Закрывающая круглая скобка        | `)`        |
| 11 | `lbracket` | Открывающая квадратная скобка     | `[`        |
| 12 | `rbracket` | Закрывающая квадратная скобка     | `]`        |
| 13 | `semi`     | Точка с запятой                   | `;`        |
| 14 | `lt`       | Меньше                            | `<`        |
| 15 | `gt`       | Больше                            | `>`        |
| 16 | `le`       | Меньше или равно                  | `<=`       |
| 17 | `ge`       | Больше или равно                  | `>=`       |
| 18 | `eq`       | Равно                             | `==`       |
| 19 | `ne`       | Не равно                          | `!=`       |
| 20 | `kw_if`    | Ключевое слово `if`               | `if`       |
| 21 | `kw_then`  | Ключевое слово `then`             | `then`     |
| 22 | `kw_else`  | Ключевое слово `else`             | `else`     |
| 23 | `kw_end`   | Ключевое слово `end`              | `end`      |
| 24 | `kw_while` | Ключевое слово `while`            | `while`    |
| 25 | `kw_do`    | Ключевое слово `do`               | `do`       |
| 26 | `kw_input` | Ключевое слово `input`            | `input`    |
| 27 | `kw_output`| Ключевое слово `output`           | `output`   |
| 28 | `eof`      | Конец входного потока             | —          |

---

### 1.2 Классы входных символов

| Класс | Символы                          | Комментарий                              |
|-------|----------------------------------|------------------------------------------|
| `L`   | `a`–`z`, `A`–`Z`, `_`           | Буква или знак подчёркивания             |
| `D`   | `0`–`9`                          | Цифра                                    |
| `.`   | `.`                              | Точка (разделитель дробной части)         |
| `op1` | `+` `-` `*` `/` `(` `)` `[` `]` `;` | Однозначные операторы и разделители  |
| `<`   | `<`                              | Начало `<` или `<=`                      |
| `>`   | `>`                              | Начало `>` или `>=`                      |
| `=`   | `=`                              | Начало `=` или `==`                      |
| `!`   | `!`                              | Начало `!=`                              |
| `DQ`  | `"`                              | Двойная кавычка (начало/конец строки)    |
| `SP`  | пробел, `\t`, `\n`, `\r`         | Пробельные символы                       |
| `$`   | конец потока                     | EOF                                      |
| `?`   | всё остальное                    | Недопустимый символ вне строки; любой символ внутри строки |

---

### 1.3 Таблица переходов автомата лексического анализатора

**Состояния:**

| Состояние   | Описание                                              |
|-------------|-------------------------------------------------------|
| `START`     | Начальное (ожидание следующей лексемы)                |
| `IN_ID`     | Считывается идентификатор (первый символ — `L`)       |
| `IN_INT`    | Считывается целая часть числа                         |
| `IN_FLOAT`  | Считывается дробная часть числа                       |
| `IN_STR`    | Считывается строковый литерал (между двойными кавычками) |
| `AFTER_LT`  | Считан `<`, ожидаем возможный `=`                     |
| `AFTER_GT`  | Считан `>`, ожидаем возможный `=`                     |
| `AFTER_EQ`  | Считан `=`, ожидаем возможный `=`                     |
| `AFTER_NOT` | Считан `!`, ожидаем обязательный `=`                  |
| `ERR`       | Ошибочное состояние                                   |

`START↺` означает переход в `START` с возвратом текущего символа в поток.

**Таблица переходов:**

| Состояние      | `L`       | `D`       | `.`       | `op1`     | `<`       | `>`       | `=`       | `!`       | `DQ`      | `SP`      | `$`       | `?`    |
|----------------|-----------|-----------|-----------|-----------|-----------|-----------|-----------|-----------|-----------|-----------|-----------|--------|
| **START**      | IN_ID     | IN_INT    | ERR       | START     | AFTER_LT  | AFTER_GT  | AFTER_EQ  | AFTER_NOT | IN_STR    | START     | START     | ERR    |
| **IN_ID**      | IN_ID     | IN_ID     | START↺    | START↺    | START↺    | START↺    | START↺    | START↺    | START↺    | START↺    | START↺    | START↺ |
| **IN_INT**     | START↺    | IN_INT    | IN_FLOAT  | START↺    | START↺    | START↺    | START↺    | START↺    | START↺    | START↺    | START↺    | START↺ |
| **IN_FLOAT**   | START↺    | IN_FLOAT  | ERR       | START↺    | START↺    | START↺    | START↺    | START↺    | START↺    | START↺    | START↺    | START↺ |
| **IN_STR**     | IN_STR    | IN_STR    | IN_STR    | IN_STR    | IN_STR    | IN_STR    | IN_STR    | IN_STR    | START     | IN_STR    | ERR       | IN_STR |
| **AFTER_LT**   | START↺    | START↺    | START↺    | START↺    | START↺    | START↺    | START     | START↺    | START↺    | START↺    | START↺    | START↺ |
| **AFTER_GT**   | START↺    | START↺    | START↺    | START↺    | START↺    | START↺    | START     | START↺    | START↺    | START↺    | START↺    | START↺ |
| **AFTER_EQ**   | START↺    | START↺    | START↺    | START↺    | START↺    | START↺    | START     | START↺    | START↺    | START↺    | START↺    | START↺ |
| **AFTER_NOT**  | ERR       | ERR       | ERR       | ERR       | ERR       | ERR       | START     | ERR       | ERR       | ERR       | ERR       | ERR    |

**Действия при переходе в START:**

| Откуда      | По какому символу    | Выдаваемая лексема                                  |
|-------------|----------------------|-----------------------------------------------------|
| START       | `+`                  | `plus`                                              |
| START       | `-`                  | `minus`                                             |
| START       | `*`                  | `mul`                                               |
| START       | `/`                  | `div`                                               |
| START       | `(`                  | `lparen`                                            |
| START       | `)`                  | `rparen`                                            |
| START       | `[`                  | `lbracket`                                          |
| START       | `]`                  | `rbracket`                                          |
| START       | `;`                  | `semi`                                              |
| START       | `SP`                 | пропуск, ничего не выдается                         |
| START       | `$`                  | `eof`                                               |
| IN_ID       | любой (↺)            | `id` или ключевое слово                             |
| IN_INT      | любой кроме `D` (↺)  | `num` (целое)                                       |
| IN_FLOAT    | любой кроме `D` (↺)  | `num` (дробное)                                     |
| IN_STR      | `"` (закрывающая)    | `str` (значение токена включает обе кавычки)        |
| AFTER_LT    | `=`                  | `le`                                                |
| AFTER_LT    | любой кроме `=` (↺)  | `lt`                                                |
| AFTER_GT    | `=`                  | `ge`                                                |
| AFTER_GT    | любой кроме `=` (↺)  | `gt`                                                |
| AFTER_EQ    | `=`                  | `eq`                                                |
| AFTER_EQ    | любой кроме `=` (↺)  | `assign`                                            |
| AFTER_NOT   | `=`                  | `ne`                                                |

---

## 2. КС-грамматика языка

### Программа и список операторов

```
(1)  Program  → StmtList
```

```
(2)  StmtList → Stmt StmtList
(3)  StmtList → ε
```

---

### Оператор (Stmt)

```
(4)  Stmt → id AssignTail semi
```
Идентификатор: `переменная_или_элемент_массива правая_часть_равенства ;`

```
(5)  Stmt → kw_if lparen Cond rparen kw_then StmtList IfTail
```
Условный оператор: `if ( условие ) then список_операторов ...конец_if`.

```
(6)  Stmt → kw_while lparen Cond rparen kw_do StmtList kw_end
```
Цикл: `while ( условие ) do список_операторов end`.

```
(7)  Stmt → kw_input lparen id ArrayOpt rparen semi
```
Ввод: `input( переменная_или_элемент_массива );`.

```
(8)  Stmt → kw_output lparen Expr rparen semi
```
Вывод: `output( выражение );`.

---

### Вспомогательные нетерминалы

```
(9)  AssignTail → assign Expr
(10) AssignTail → lbracket Expr rbracket assign Expr
```
`= выражение`  или `[ индекс ] = выражение`

```
(11) IfTail → kw_end
(12) IfTail → kw_else StmtList kw_end
```
`end` или `else список_операторов end`.

```
(13) ArrayOpt → lbracket Expr rbracket
(14) ArrayOpt → ε
```
`[ выражение ]` или ничего
---

### Условия

```
(15) Cond → Expr RelOp Expr
```
`выражение знак_неравентсва выражение`

```
(16) RelOp → lt      (17) RelOp → gt
(18) RelOp → le      (19) RelOp → ge
(20) RelOp → eq      (21) RelOp → ne
```
Операторы сравнения: `<`, `>`, `<=`, `>=`, `==`, `!=`.

---

### Выражения

Три уровня приоритета: сложение/вычитание < умножение/деление < всё остальное.

```
(22) Expr → Expr plus Term
(23) Expr → Expr minus Term
(24) Expr → Term
```

```
(25) Term → Term mul Factor
(26) Term → Term div Factor
(27) Term → Factor
```

```
(28) Factor → lparen Expr rparen
(29) Factor → id FactorTail
(30) Factor → num
(33) Factor → str
```

```
(31) FactorTail → lbracket Expr rbracket
(32) FactorTail → ε
```

---

## 3. КС-грамматика в нестрогой нормальной форме Грейбах

**Устранение левой рекурсии для Expr и Term:**

```
Expr  → Term ExprTail
ExprTail → plus Term ExprTail
ExprTail → minus Term ExprTail
ExprTail → ε

Term  → Factor TermTail
TermTail → mul Factor TermTail
TermTail → div Factor TermTail
TermTail → ε
```

**Подстановка нетерминала Factor в Term, затем в Expr и Cond:**

```
Term  → lparen Expr rparen TermTail
Term  → id FactorTail TermTail
Term  → num TermTail

Expr  → lparen Expr rparen TermTail ExprTail
Expr  → id FactorTail TermTail ExprTail
Expr  → num TermTail ExprTail

Cond  → lparen Expr rparen TermTail ExprTail RelOp Expr
Cond  → id FactorTail TermTail ExprTail RelOp Expr
Cond  → num TermTail ExprTail RelOp Expr
```

**Подстановка нетерминала Stmt в StmtList:**

```
StmtList → id AssignTail semi StmtList
StmtList → kw_if lparen Cond rparen kw_then StmtList IfTail StmtList
StmtList → kw_while lparen Cond rparen kw_do StmtList kw_end StmtList
StmtList → kw_input lparen id ArrayOpt rparen semi StmtList
StmtList → kw_output lparen Expr rparen semi StmtList
StmtList → ε
```

**Подстановка StmtList в Program:**

```
Program → id AssignTail semi StmtList
Program → kw_if lparen Cond rparen kw_then StmtList IfTail StmtList
Program → kw_while lparen Cond rparen kw_do StmtList kw_end StmtList
Program → kw_input lparen id ArrayOpt rparen semi StmtList
Program → kw_output lparen Expr rparen semi StmtList
Program → ε
```

### Полная грамматика в нестрогой НФГ

| №  | Правило |
|----|---------|
| 1  | `Program → id AssignTail semi StmtList` |
| 2  | `Program → kw_if lparen Cond rparen kw_then StmtList IfTail StmtList` |
| 3  | `Program → kw_while lparen Cond rparen kw_do StmtList kw_end StmtList` |
| 4  | `Program → kw_input lparen id ArrayOpt rparen semi StmtList` |
| 5  | `Program → kw_output lparen Expr rparen semi StmtList` |
| 6  | `Program → ε` |
| 7  | `StmtList → id AssignTail semi StmtList` |
| 8  | `StmtList → kw_if lparen Cond rparen kw_then StmtList IfTail StmtList` |
| 9  | `StmtList → kw_while lparen Cond rparen kw_do StmtList kw_end StmtList` |
| 10 | `StmtList → kw_input lparen id ArrayOpt rparen semi StmtList` |
| 11 | `StmtList → kw_output lparen Expr rparen semi StmtList` |
| 12 | `StmtList → ε` |
| 13 | `AssignTail → assign Expr` |
| 14 | `AssignTail → lbracket Expr rbracket assign Expr` |
| 15 | `IfTail → kw_end` |
| 16 | `IfTail → kw_else StmtList kw_end` |
| 17 | `ArrayOpt → lbracket Expr rbracket` |
| 18 | `ArrayOpt → ε` |
| 19 | `Cond → lparen Expr rparen TermTail ExprTail RelOp Expr` |
| 20 | `Cond → id FactorTail TermTail ExprTail RelOp Expr` |
| 21 | `Cond → num TermTail ExprTail RelOp Expr` |
| 22 | `RelOp → lt` |
| 23 | `RelOp → gt` |
| 24 | `RelOp → le` |
| 25 | `RelOp → ge` |
| 26 | `RelOp → eq` |
| 27 | `RelOp → ne` |
| 28 | `Expr → lparen Expr rparen TermTail ExprTail` |
| 29 | `Expr → id FactorTail TermTail ExprTail` |
| 30 | `Expr → num TermTail ExprTail` |
| 31 | `ExprTail → plus Term ExprTail` |
| 32 | `ExprTail → minus Term ExprTail` |
| 33 | `ExprTail → ε` |
| 34 | `Term → lparen Expr rparen TermTail` |
| 35 | `Term → id FactorTail TermTail` |
| 36 | `Term → num TermTail` |
| 37 | `TermTail → mul Factor TermTail` |
| 38 | `TermTail → div Factor TermTail` |
| 39 | `TermTail → ε` |
| 40 | `Factor → lparen Expr rparen` |
| 41 | `Factor → id FactorTail` |
| 42 | `Factor → num` |
| 43 | `FactorTail → lbracket Expr rbracket` |
| 44 | `FactorTail → ε` |
| 45 | `Factor → str` |
| 46 | `Term → str TermTail` |
| 47 | `Expr → str TermTail ExprTail` |
| 48 | `Cond → str TermTail ExprTail RelOp Expr` |

---

## 3.1 Таблица LL(1)-анализатора

Таблица управляет нисходящим разбором: по текущему нетерминалу на вершине стека и текущей лексеме на входе выбирается номер правила грамматики (нумерация совпадает с разделом 3). Пустая клетка означает синтаксическую ошибку.

**Обозначения:** номер в клетке — номер применяемого правила грамматики.

### Sub-table 1: Program и StmtList

| Нетерминал | `id` | `if` | `while` | `input` | `output` | `end` | `else` | `$` |
|---|---|---|---|---|---|---|---|---|
| **Program** | 1 | 2 | 3 | 4 | 5 | | | 6 |
| **StmtList** | 7 | 8 | 9 | 10 | 11 | 12 | 12 | 12 |

### Sub-table 2: AssignTail, IfTail, ArrayOpt

| Нетерминал | `:=` | `[` | `end` | `else` | `)` |
|---|---|---|---|---|---|
| **AssignTail** | 13 | 14 | | | |
| **IfTail** | | | 15 | 16 | |
| **ArrayOpt** | | 17 | | | 18 |

### Sub-table 3: Cond и RelOp

| Нетерминал | `(` | `id` | `num` | `str` | `<` | `>` | `<=` | `>=` | `==` | `!=` |
|---|---|---|---|---|---|---|---|---|---|---|
| **Cond** | 19 | 20 | 21 | 48 | | | | | | |
| **RelOp** | | | | | 22 | 23 | 24 | 25 | 26 | 27 |

### Sub-table 4: Expr и ExprTail

| Нетерминал | `(` | `id` | `num` | `str` | `+` | `-` | `;` | `)` | `]` | `<` | `>` | `<=` | `>=` | `==` | `!=` |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **Expr** | 28 | 29 | 30 | 47 | | | | | | | | | | | |
| **ExprTail** | | | | | 31 | 32 | 33 | 33 | 33 | 33 | 33 | 33 | 33 | 33 | 33 |

### Sub-table 5: Term, TermTail, Factor, FactorTail

| Нетерминал | `(` | `id` | `num` | `str` | `*` | `/` | `+` | `-` | `;` | `)` | `]` | `[` | `<` | `>` | `<=` | `>=` | `==` | `!=` |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **Term** | 34 | 35 | 36 | 46 | | | | | | | | | | | | | | |
| **TermTail** | | | | | 37 | 38 | 39 | 39 | 39 | 39 | 39 | | 39 | 39 | 39 | 39 | 39 | 39 |
| **Factor** | 40 | 41 | 42 | 45 | | | | | | | | | | | | | | |
| **FactorTail** | | | | | 44 | 44 | 44 | 44 | 44 | 44 | 44 | 43 | 44 | 44 | 44 | 44 | 44 | 44 |

---

## 4. Семантические действия для генерации ОПС

Семантические действия встраиваются в LL(1)-разбор: каждое правило грамматики дополняется списком действий, привязанных к позициям между символами правой части.

### 4.1 Приоритет операторов

Приоритет арифметических операторов кодируется непосредственно в грамматике через уровни вложенности нетерминалов:

- `Expr` — сложение и вычитание (низший приоритет)
- `Term` — умножение и деление
- `Factor` — атомарное выражение: число, переменная, скобки (высший приоритет)

### 4.2 Генерация меток

Для условных переходов и циклов используется механизм «заглушек»:

```
placeholder() → добавляет в ОПС элемент LABEL(None), возвращает его индекс
patch(idx)    → записывает в ops[idx].value текущую длину ОПС (= целевой адрес)
```

Таким образом, метка создаётся заранее с пустым адресом, а нужное значение подставляется позже, когда становится известна целевая позиция.

### 4.3 Таблица семантических действий

Для каждого правила `A → X₀ X₁ … Xₙ₋₁` определён список из **n+1 слотов**:

```
[ a₀,  X₀,  a₁,  X₁,  a₂,  …,  Xₙ₋₁,  aₙ ]
```

Слот `aᵢ` срабатывает **после** обработки `Xᵢ₋₁` и **перед** обработкой `Xᵢ` (слот `a₀` — до первого символа, слот `aₙ` — после последнего). Пустые слоты в таблице не показаны.

В таблице ниже правило записано с явными слотами: `«действие»` обозначает непустой слот на своей позиции.

| № | Правило с действиями |
|---|----------------------|
| 1, 7 | `id` «save_lhs» `AssignTail semi StmtList` |
| 2, 8 | `kw_if lparen Cond rparen kw_then` «if_after_cond» `StmtList IfTail StmtList` |
| 3, 9 | `kw_while lparen` «while_before_cond» `Cond rparen kw_do` «while_after_cond» `StmtList kw_end` «while_end» `StmtList` |
| 4, 10 | `kw_input lparen id` «save_lhs» `ArrayOpt rparen semi StmtList` |
| 5, 11 | `kw_output lparen Expr rparen` «emit_output» `semi StmtList` |
| 13 | `assign Expr` «emit_assign» |
| 14 | «emit_var_lhs» `lbracket Expr rbracket assign Expr` «emit_arr_assign» |
| 15 | `kw_end` «if_end» |
| 16 | `kw_else` «if_before_else» `StmtList kw_end` «if_after_end» |
| 17 | «emit_var_lhs» `lbracket Expr rbracket` «emit_input_arr_op» |
| 18 | «emit_input_scalar» *(пустое правило)* |
| 19 | `lparen Expr rparen TermTail ExprTail RelOp Expr` «emit_relop» |
| 20 | `id` «emit_var» `FactorTail TermTail ExprTail RelOp Expr` «emit_relop» |
| 21 | `num` «emit_num» `TermTail ExprTail RelOp Expr` «emit_relop» |
| 22–27 | `lt`/`gt`/`le`/`ge`/`eq`/`ne` «save_relop» |
| 29, 35, 41 | `id` «emit_var» `…` |
| 30, 36, 42 | `num` «emit_num» `…` |
| 45 | `str` «emit_str» |
| 46 | `str` «emit_str» `TermTail` |
| 47 | `str` «emit_str» `TermTail ExprTail` |
| 48 | `str` «emit_str» `TermTail ExprTail RelOp Expr` «emit_relop» |
| 31 | `plus Term` «emit_plus» `ExprTail` |
| 32 | `minus Term` «emit_minus» `ExprTail` |
| 37 | `mul Factor` «emit_mul» `TermTail` |
| 38 | `div Factor` «emit_div» `TermTail` |
| 43 | `lbracket Expr rbracket` «emit_arr_read» |

**Описание действий:**

| Действие | Что делает |
|----------|------------|
| `save_lhs` | сохраняет `last_tok.value` как имя левой части присваивания |
| `save_relop` | сохраняет тип оператора сравнения |
| `emit_var` | выдаёт `VAR last_tok.value` в ОПС |
| `emit_var_lhs` | выдаёт `VAR lhs_id` в ОПС |
| `emit_num` | выдаёт `NUM last_tok.value` (int или float) в ОПС |
| `emit_relop` | выдаёт `OP` сохранённого оператора сравнения |
| `emit_plus/minus/mul/div` | выдаёт соответствующую `OP` в ОПС |
| `emit_arr_read` | выдаёт `OP '[]'` |
| `emit_assign` | выдаёт `VAR lhs_id`, затем `OP ':='` |
| `emit_arr_assign` | выдаёт `OP '[]:='` |
| `emit_input_scalar` | выдаёт `VAR lhs_id`, затем `OP 'INPUT'` |
| `emit_input_arr_op` | выдаёт `OP 'INPUT[]'` |
| `emit_str` | выдаёт `STR last_tok.value` (без кавычек) в ОПС |
| `emit_output` | выдаёт `OP 'OUTPUT'` |
| `if_after_cond` | `placeholder()` → L1; выдаёт `OP 'JF'` |
| `if_end` | `patch(L1)` |
| `if_before_else` | `patch(L1)`; `placeholder()` → L2; выдаёт `OP 'JMP'` |
| `if_after_end` | `patch(L2)` |
| `while_before_cond` | запоминает `len(ops)` как L1 |
| `while_after_cond` | `placeholder()` → L2; выдаёт `OP 'JF'` |
| `while_end` | выдаёт `LABEL L1`, `OP 'JMP'`; `patch(L2)` |

---

## 5. Список операций ОПС

| Символ   | Арность | Описание                                              |
|----------|---------|-------------------------------------------------------|
| `+`      | бинарный | Сложение двух чисел или конкатенация двух строк       |
| `-`      | бинарный | Вычитание                                             |
| `*`      | бинарный | Умножение                                             |
| `/`      | бинарный | Деление                                               |
| `<`      | бинарный | Сравнение «меньше», результат 0 или 1                 |
| `>`      | бинарный | Сравнение «больше»                                    |
| `<=`     | бинарный | Меньше или равно                                      |
| `>=`     | бинарный | Больше или равно                                      |
| `==`     | бинарный | Равенство (числа или строки)                          |
| `!=`     | бинарный | Неравенство (числа или строки)                        |
| `:=`     | бинарный | Присваивание: `(значение, имя_переменной) → var[имя] = значение` |
| `JMP`    | унарный  | Безусловный переход: `(метка) → перейти на метку`     |
| `JF`     | бинарный | Переход по лжи: `(условие, метка) → если 0, перейти`  |
| `INPUT`  | унарный  | Ввод: `(имя_переменной) → читать с входа в var[имя]`  |
| `OUTPUT` | унарный  | Вывод: `(значение) → вывести на экран`                |
| `[]`     | бинарный | Чтение элемента массива: `(имя, индекс) → arr[i]`     |
| `[]:=`   | тернарный| Запись в массив: `(имя, индекс, значение) → arr[i] = значение` |

---

## 6. Формат ОПС

### 6.1 Структура программы в ОПС

ОПС — это одномерный массив элементов, каждый из которых имеет тип и значение.

| Тип элемента | Описание                               | Примеры                     |
|--------------|----------------------------------------|-----------------------------|
| `NUM`        | Числовая константа (int или float)     | `42`, `3.14`                |
| `STR`        | Строковая константа                    | `hello`, `world`            |
| `VAR`        | Имя переменной (строка)                | `"x"`, `"arr"`              |
| `LABEL`      | Метка перехода (целое — индекс в ОПС)  | `7`, `15`                   |
| `OP`         | Операция                               | `+`, `:=`, `JF`, `OUTPUT`   |

### 6.2 Правила выполнения ОПС (интерпретатор)

Интерпретатор работает со стеком и счётчиком команд `ip`:

| Элемент ОПС | Действие интерпретатора                                          |
|-------------|------------------------------------------------------------------|
| `NUM v`     | push(`v`)                                                        |
| `STR s`     | push(`s`) — строковое значение                                   |
| `VAR x`     | push(ссылка на переменную `x`)                                   |
| `LABEL L`   | push(`L`) — целое число (используется для `JMP`/`JF`)            |
| `+`         | b=pop(), a=pop(), push(a+b)                                      |
| `-`         | b=pop(), a=pop(), push(a−b)                                      |
| `*`         | b=pop(), a=pop(), push(a*b)                                      |
| `/`         | b=pop(), a=pop(), push(a/b)                                      |
| *relop*     | b=pop(), a=pop(), push(1 если a relop b, иначе 0)               |
| `:=`        | name=pop(), val=pop(), env[name]=val                             |
| `JMP`       | L=pop(), ip=L                                                    |
| `JF`        | L=pop(), cond=pop(), если cond==0: ip=L                         |
| `INPUT`     | name=pop(), env[name]=read\_from\_stdin()                        |
| `OUTPUT`    | val=pop(), вывести val на экран                                  |
| `[]`        | i=pop(), name=pop(), push(arrays[name][i])                       |
| `[]:=`      | val=pop(), i=pop(), name=pop(), arrays[name][i]=val              |

### 6.3 Пример трансляции

**Исходный код:**
```
x = a + b * 2;
```

**ОПС:**
```
VAR a  |  VAR b  |  NUM 2  |  *  |  +  |  VAR x  |  :=
```

---

**Исходный код:**
```
if (x < 10) then
    output(x);
else
    output(0);
end
```

**ОПС:**
```
 0: VAR x
 1: NUM 10
 2: <
 3: LABEL 7        ← L1 (адрес ветки else)
 4: JF
 5: VAR x
 6: OUTPUT
 7: LABEL 10       ← L2 (адрес после end)  (← сюда прыгает JF при ложном условии)
 8: JMP
 9: NUM 0          ← ветка else начинается здесь (позиция 9 = L1)
10: OUTPUT
                   ← здесь позиция 10 = L2 (конец оператора)
```

> Метки разрешаются после компиляции всего оператора (двухпроходная расстановка меток или список «зашивок»).

---

**Исходный код:**
```
while (i < n) do
    i = i + 1;
end
```

**ОПС:**
```
 0: VAR i          ← начало условия (= L1)
 1: VAR n
 2: <
 3: LABEL 8        ← L2 (адрес после цикла)
 4: JF
 5: VAR i
 6: NUM 1
 7: +
 8: VAR i          ← (это уже тело; нет, продолжим нумерацию корректно)
```

Корректная нумерация:
```
 0: VAR i          ← L1 = 0
 1: VAR n
 2: <
 3: LABEL 9        ← L2
 4: JF
 5: VAR i
 6: NUM 1
 7: +
 8: VAR i
 9: (следующий оператор) ← L2 = 9
... (вставка JMP L1 перед L2)
```

Полная ОПС цикла:
```
 0: VAR i
 1: VAR n
 2: <
 3: LABEL 9
 4: JF
 5: VAR i
 6: NUM 1
 7: +
 8: VAR i
... (:= тело)
 N: LABEL 0
N+1: JMP
     ← здесь L2 = N+2
```
