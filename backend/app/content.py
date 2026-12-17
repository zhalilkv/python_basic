"""Course content: lessons with theory, a quiz and an automatically checked exercise.

Theory is a list of blocks:
  {"type": "text", "html": "..."}   – explanation (trusted HTML written by the author)
  {"type": "code", "code": "..."}   – runnable example the learner can edit and run
  {"type": "tip",  "html": "..."}   – highlighted hint

Exercise tests are {"call": <expression>, "expected": <repr of the expected value>}.
"""

LESSONS = [
    # ------------------------------------------------------------------ 1
    {
        "slug": "hello-python",
        "icon": "👋",
        "title": "Привет, Python!",
        "summary": "Первая программа, функция print() и переменные.",
        "theory": [
            {"type": "text", "html": "<p><b>Python</b> — простой и мощный язык программирования. "
             "На нём пишут сайты, игры, анализируют данные и создают искусственный интеллект.</p>"
             "<p>Функция <code>print()</code> выводит текст на экран. Текст пишется в кавычках.</p>"},
            {"type": "code", "code": 'print("Привет, мир!")\nprint("Я учу Python")'},
            {"type": "text", "html": "<p><b>Переменная</b> — это «коробка» с именем, в которой хранится значение. "
             "Значение кладётся в переменную знаком <code>=</code>.</p>"},
            {"type": "code", "code": 'name = "Аня"\nage = 20\nprint("Меня зовут", name)\nprint("Мне", age, "лет")'},
            {"type": "tip", "html": "Имена переменных пишут маленькими буквами, слова разделяют "
             "подчёркиванием: <code>user_name</code>, <code>total_score</code>."},
            {"type": "text", "html": "<p>Строка с <code>f</code> перед кавычками (f-строка) позволяет "
             "вставлять переменные прямо в текст через фигурные скобки:</p>"},
            {"type": "code", "code": 'hero = "Пайтон"\nlevel = 5\nprint(f"Герой {hero} достиг уровня {level}!")'},
        ],
        "quiz": [
            {"question": "Какая функция выводит текст на экран?",
             "options": ["echo()", "print()", "write()", "show()"], "answer": 1,
             "explanation": "В Python для вывода используется print()."},
            {"question": "Что выведет этот код?", "code": 'x = 5\nx = 7\nprint(x)',
             "options": ["5", "7", "12", "Ошибку"], "answer": 1,
             "explanation": "Новое значение заменяет старое: в x лежит 7."},
            {"question": "Какое имя переменной допустимо в Python?",
             "options": ["2player", "my-score", "my_score", "class"], "answer": 2,
             "explanation": "Имя не может начинаться с цифры, содержать дефис или быть ключевым словом."},
            {"question": "Что выведет код?", "code": 'name = "Кот"\nprint(f"Привет, {name}!")',
             "options": ["Привет, {name}!", "Привет, Кот!", "Привет, name!", "Ошибку"], "answer": 1,
             "explanation": "f-строка подставляет значение переменной вместо {name}."},
            {"question": "Каким символом начинается комментарий в Python?",
             "options": ["//", "#", "--", "/*"], "answer": 1,
             "explanation": "Всё после # до конца строки Python игнорирует."},
        ],
        "exercise": {
            "title": "Приветствие героя",
            "description": "Напишите функцию <code>greet(name)</code>, которая возвращает строку "
                           "<code>\"Привет, &lt;name&gt;!\"</code>. Например, <code>greet(\"Аня\")</code> → "
                           "<code>\"Привет, Аня!\"</code>.",
            "starter": 'def greet(name):\n    # верните строку-приветствие\n    return ""\n',
            "hint": "Используйте f-строку: return f\"Привет, {name}!\"",
            "solution": 'def greet(name):\n    return f"Привет, {name}!"\n',
            "tests": [
                {"call": 'greet("Аня")', "expected": "'Привет, Аня!'"},
                {"call": 'greet("Python")', "expected": "'Привет, Python!'"},
                {"call": 'greet("")', "expected": "'Привет, !'"},
            ],
        },
    },
    # ------------------------------------------------------------------ 2
    {
        "slug": "data-types",
        "icon": "🔢",
        "title": "Числа и типы данных",
        "summary": "int, float, str, bool, арифметика и преобразование типов.",
        "theory": [
            {"type": "text", "html": "<p>У каждого значения есть <b>тип</b>:</p><ul>"
             "<li><code>int</code> — целые числа: <code>42</code></li>"
             "<li><code>float</code> — дробные числа: <code>3.14</code></li>"
             "<li><code>str</code> — строки: <code>\"текст\"</code></li>"
             "<li><code>bool</code> — логические: <code>True</code> или <code>False</code></li></ul>"},
            {"type": "code", "code": 'print(type(42))\nprint(type(3.14))\nprint(type("hi"))\nprint(type(True))'},
            {"type": "text", "html": "<p>Арифметика: <code>+ - * /</code>, а ещё <code>//</code> — "
             "целочисленное деление, <code>%</code> — остаток, <code>**</code> — степень.</p>"},
            {"type": "code", "code": 'print(7 / 2)   # 3.5\nprint(7 // 2)  # 3\nprint(7 % 2)   # 1\nprint(2 ** 10) # 1024'},
            {"type": "text", "html": "<p>Типы можно преобразовывать функциями <code>int()</code>, "
             "<code>float()</code>, <code>str()</code>. Функция <code>input()</code> всегда возвращает строку!</p>"},
            {"type": "code", "code": 'a = "10"\nb = "5"\nprint(a + b)            # склеивание строк\nprint(int(a) + int(b))  # сложение чисел\nprint(round(2.567, 1))'},
            {"type": "tip", "html": "<code>round(x, n)</code> округляет число до <code>n</code> знаков после запятой."},
        ],
        "quiz": [
            {"question": "Какой тип у значения 3.0?",
             "options": ["int", "float", "str", "bool"], "answer": 1,
             "explanation": "Число с точкой — это float, даже если дробная часть равна нулю."},
            {"question": "Чему равно 17 // 5?", "options": ["3.4", "3", "2", "4"], "answer": 1,
             "explanation": "// отбрасывает дробную часть: 17 / 5 = 3.4 → 3."},
            {"question": "Чему равно 17 % 5?", "options": ["3", "2", "0", "3.4"], "answer": 1,
             "explanation": "% — остаток от деления: 17 = 5·3 + 2."},
            {"question": "Что выведет код?", "code": 'print("3" + "4")',
             "options": ["7", "34", "Ошибку", "3 4"], "answer": 1,
             "explanation": "Для строк + означает склеивание."},
            {"question": "Какой тип возвращает input()?",
             "options": ["int", "float", "str", "Зависит от ввода"], "answer": 2,
             "explanation": "input() всегда возвращает строку, её нужно преобразовывать самостоятельно."},
        ],
        "exercise": {
            "title": "Термометр",
            "description": "Напишите функцию <code>to_celsius(f)</code>, которая переводит градусы "
                           "Фаренгейта в Цельсий по формуле <code>(f - 32) * 5 / 9</code> и округляет "
                           "результат до 1 знака после запятой.",
            "starter": "def to_celsius(f):\n    pass\n",
            "hint": "return round((f - 32) * 5 / 9, 1)",
            "solution": 'def to_celsius(f):\n    return round((f - 32) * 5 / 9, 1)\n',
            "tests": [
                {"call": "to_celsius(212)", "expected": "100.0"},
                {"call": "to_celsius(32)", "expected": "0.0"},
                {"call": "to_celsius(100)", "expected": "37.8"},
                {"call": "to_celsius(-40)", "expected": "-40.0"},
            ],
        },
    },
    # ------------------------------------------------------------------ 3
    {
        "slug": "strings",
        "icon": "🔤",
        "title": "Строки",
        "summary": "Индексы, срезы и полезные методы строк.",
        "theory": [
            {"type": "text", "html": "<p>Строка — последовательность символов. У каждого символа есть "
             "<b>индекс</b>, счёт начинается с нуля. Отрицательный индекс считает с конца.</p>"},
            {"type": "code", "code": 'word = "Python"\nprint(word[0])   # P\nprint(word[-1])  # n\nprint(len(word)) # 6'},
            {"type": "text", "html": "<p><b>Срез</b> <code>s[start:stop:step]</code> вырезает часть строки "
             "(<code>stop</code> не включается).</p>"},
            {"type": "code", "code": 'word = "Python"\nprint(word[0:3])  # Pyt\nprint(word[2:])   # thon\nprint(word[::-1]) # nohtyP — разворот'},
            {"type": "text", "html": "<p>Полезные методы: <code>upper()</code>, <code>lower()</code>, "
             "<code>strip()</code>, <code>replace()</code>, <code>split()</code>, <code>count()</code>.</p>"},
            {"type": "code", "code": 'text = "  Я люблю Python  "\nprint(text.strip())\nprint(text.upper())\nprint(text.replace("Python", "кодить"))\nprint("a,b,c".split(","))'},
            {"type": "tip", "html": "Строки неизменяемы: методы не меняют строку, а возвращают новую."},
        ],
        "quiz": [
            {"question": "Что выведет код?", "code": 's = "hello"\nprint(s[1])',
             "options": ["h", "e", "l", "Ошибку"], "answer": 1,
             "explanation": "Индексы начинаются с 0, поэтому s[1] — это 'e'."},
            {"question": "Что вернёт \"Python\"[-2]?", "options": ["n", "o", "h", "P"], "answer": 1,
             "explanation": "-1 — последний символ (n), -2 — предпоследний (o)."},
            {"question": "Что выведет код?", "code": 'print("abcdef"[1:4])',
             "options": ["abcd", "bcd", "bcde", "cde"], "answer": 1,
             "explanation": "Срез берёт индексы 1, 2, 3 — конец не включается."},
            {"question": "Как перевести строку s в верхний регистр?",
             "options": ["s.upper()", "upper(s)", "s.toUpper()", "s.capital()"], "answer": 0,
             "explanation": "Метод upper() возвращает строку большими буквами."},
            {"question": "Что вернёт \"a b c\".split()?",
             "options": ['"abc"', "['a', 'b', 'c']", "('a', 'b', 'c')", "3"], "answer": 1,
             "explanation": "split() без аргументов делит строку по пробелам и возвращает список."},
        ],
        "exercise": {
            "title": "Палиндром",
            "description": "Напишите функцию <code>is_palindrome(text)</code>, которая возвращает "
                           "<code>True</code>, если строка читается одинаково в обе стороны "
                           "(без учёта регистра и пробелов), иначе <code>False</code>.",
            "starter": "def is_palindrome(text):\n    pass\n",
            "hint": "Уберите пробелы replace(\" \", \"\"), приведите к lower() и сравните со срезом [::-1].",
            "solution": 'def is_palindrome(text):\n    cleaned = text.replace(" ", "").lower()\n    return cleaned == cleaned[::-1]\n',
            "tests": [
                {"call": 'is_palindrome("level")', "expected": "True"},
                {"call": 'is_palindrome("Python")', "expected": "False"},
                {"call": 'is_palindrome("А роза упала на лапу Азора")', "expected": "True"},
                {"call": 'is_palindrome("")', "expected": "True"},
            ],
        },
    },
    # ------------------------------------------------------------------ 4
    {
        "slug": "conditions",
        "icon": "🔀",
        "title": "Условия",
        "summary": "if, elif, else, сравнения и логические операторы.",
        "theory": [
            {"type": "text", "html": "<p>Условие позволяет программе принимать решения. Блок кода "
             "внутри <code>if</code> выполняется, только если условие истинно. "
             "<b>Отступ</b> (4 пробела) показывает, какой код внутри блока.</p>"},
            {"type": "code", "code": 'hp = 30\nif hp > 50:\n    print("Герой полон сил")\nelif hp > 0:\n    print("Герой ранен, выпей зелье!")\nelse:\n    print("Игра окончена")'},
            {"type": "text", "html": "<p>Операторы сравнения: <code>== != &lt; &gt; &lt;= &gt;=</code>. "
             "Логические: <code>and</code> (и), <code>or</code> (или), <code>not</code> (не).</p>"},
            {"type": "code", "code": 'age = 19\nhas_ticket = True\nif age >= 18 and has_ticket:\n    print("Проходите!")\nprint(not has_ticket)'},
            {"type": "tip", "html": "Не путайте <code>=</code> (присваивание) и <code>==</code> (сравнение)."},
        ],
        "quiz": [
            {"question": "Что выведет код?", "code": 'x = 10\nif x > 5:\n    print("A")\nelse:\n    print("B")',
             "options": ["A", "B", "AB", "Ничего"], "answer": 0, "explanation": "10 > 5 — истина, выполняется ветка if."},
            {"question": "Какой оператор проверяет равенство?", "options": ["=", "==", "===", "eq"], "answer": 1,
             "explanation": "== сравнивает значения, = присваивает."},
            {"question": "Чему равно True and False?", "options": ["True", "False", "None", "Ошибка"], "answer": 1,
             "explanation": "and истинно, только если обе части истинны."},
            {"question": "Чему равно not (3 > 5)?", "options": ["True", "False", "3", "5"], "answer": 0,
             "explanation": "3 > 5 — False, а not False — True."},
            {"question": "Сколько веток elif может быть в одном if?",
             "options": ["Ни одной", "Только одна", "Сколько угодно", "Не больше трёх"], "answer": 2,
             "explanation": "elif можно писать сколько угодно раз."},
        ],
        "exercise": {
            "title": "Оценка за экзамен",
            "description": "Напишите функцию <code>grade(score)</code>: верните <code>\"A\"</code>, если "
                           "балл ≥ 90, <code>\"B\"</code> — если ≥ 75, <code>\"C\"</code> — если ≥ 50, "
                           "иначе <code>\"F\"</code>.",
            "starter": "def grade(score):\n    pass\n",
            "hint": "Проверяйте условия от большего к меньшему: if, elif, elif, else.",
            "solution": 'def grade(score):\n    if score >= 90:\n        return "A"\n    elif score >= 75:\n        return "B"\n    elif score >= 50:\n        return "C"\n    else:\n        return "F"\n',
            "tests": [
                {"call": "grade(95)", "expected": "'A'"},
                {"call": "grade(75)", "expected": "'B'"},
                {"call": "grade(60)", "expected": "'C'"},
                {"call": "grade(49)", "expected": "'F'"},
                {"call": "grade(90)", "expected": "'A'"},
            ],
        },
    },
    # ------------------------------------------------------------------ 5
    {
        "slug": "loops",
        "icon": "🔁",
        "title": "Циклы",
        "summary": "Циклы for и while, функция range(), break и continue.",
        "theory": [
            {"type": "text", "html": "<p>Цикл <code>for</code> повторяет код для каждого элемента "
             "последовательности. <code>range(n)</code> даёт числа от 0 до n-1.</p>"},
            {"type": "code", "code": 'for i in range(1, 6):\n    print("Уровень", i)\n\nfor letter in "abc":\n    print(letter)'},
            {"type": "text", "html": "<p>Цикл <code>while</code> повторяет код, пока условие истинно.</p>"},
            {"type": "code", "code": 'coins = 0\nwhile coins < 50:\n    coins += 15\n    print("Монет:", coins)'},
            {"type": "text", "html": "<p><code>break</code> прерывает цикл, <code>continue</code> "
             "переходит к следующему шагу.</p>"},
            {"type": "code", "code": 'for n in range(10):\n    if n % 2 == 0:\n        continue\n    if n > 7:\n        break\n    print(n)'},
            {"type": "tip", "html": "Следите, чтобы условие <code>while</code> когда-нибудь стало ложным, "
             "иначе получится бесконечный цикл."},
        ],
        "quiz": [
            {"question": "Какие числа даст range(3)?", "options": ["1, 2, 3", "0, 1, 2", "0, 1, 2, 3", "3"],
             "answer": 1, "explanation": "range(n) начинается с 0 и не включает n."},
            {"question": "Сколько раз выполнится тело цикла?", "code": "for i in range(2, 10, 2):\n    print(i)",
             "options": ["4", "5", "8", "10"], "answer": 0, "explanation": "Числа 2, 4, 6, 8 — четыре раза."},
            {"question": "Что делает break?", "options": ["Пропускает шаг", "Прерывает цикл",
             "Перезапускает цикл", "Ничего"], "answer": 1, "explanation": "break сразу завершает цикл."},
            {"question": "Что выведет код?", "code": "total = 0\nfor i in range(4):\n    total += i\nprint(total)",
             "options": ["4", "6", "10", "0"], "answer": 1, "explanation": "0 + 1 + 2 + 3 = 6."},
            {"question": "Когда останавливается цикл while?",
             "options": ["После 10 повторов", "Когда условие становится ложным", "Никогда", "После break или return только"],
             "answer": 1, "explanation": "while работает, пока условие истинно (или до break)."},
        ],
        "exercise": {
            "title": "FizzBuzz",
            "description": "Напишите функцию <code>fizzbuzz(n)</code>, которая возвращает список строк для "
                           "чисел от 1 до n: <code>\"Fizz\"</code> для кратных 3, <code>\"Buzz\"</code> для "
                           "кратных 5, <code>\"FizzBuzz\"</code> для кратных 15, иначе само число строкой.",
            "starter": "def fizzbuzz(n):\n    result = []\n    # ваш цикл здесь\n    return result\n",
            "hint": "Сначала проверьте делимость на 15, потом на 3 и на 5. Добавляйте в список через append().",
            "solution": 'def fizzbuzz(n):\n    result = []\n    for i in range(1, n + 1):\n        if i % 15 == 0:\n            result.append("FizzBuzz")\n        elif i % 3 == 0:\n            result.append("Fizz")\n        elif i % 5 == 0:\n            result.append("Buzz")\n        else:\n            result.append(str(i))\n    return result\n',
            "tests": [
                {"call": "fizzbuzz(5)", "expected": "['1', '2', 'Fizz', '4', 'Buzz']"},
                {"call": "fizzbuzz(15)[-1]", "expected": "'FizzBuzz'"},
                {"call": "fizzbuzz(1)", "expected": "['1']"},
                {"call": "len(fizzbuzz(30))", "expected": "30"},
            ],
        },
    },
    # ------------------------------------------------------------------ 6
    {
        "slug": "lists",
        "icon": "📋",
        "title": "Списки и кортежи",
        "summary": "Хранение коллекций, методы списков, перебор и кортежи.",
        "theory": [
            {"type": "text", "html": "<p><b>Список</b> хранит несколько значений по порядку. "
             "Его можно изменять: добавлять, удалять, сортировать элементы.</p>"},
            {"type": "code", "code": 'inventory = ["меч", "щит"]\ninventory.append("зелье")\nprint(inventory)\nprint(len(inventory))\nprint(inventory[0])'},
            {"type": "code", "code": 'scores = [40, 15, 99, 63]\nscores.sort()\nprint(scores)\nprint(max(scores), min(scores), sum(scores))\nscores.remove(15)\nprint(scores)'},
            {"type": "text", "html": "<p><b>Генератор списка</b> создаёт список одной строкой:</p>"},
            {"type": "code", "code": 'squares = [x ** 2 for x in range(1, 6)]\nprint(squares)\nevens = [x for x in range(10) if x % 2 == 0]\nprint(evens)'},
            {"type": "text", "html": "<p><b>Кортеж</b> (tuple) похож на список, но его нельзя изменить. "
             "Пишется в круглых скобках: <code>point = (3, 4)</code>.</p>"},
            {"type": "tip", "html": "Проверить, есть ли элемент в списке: <code>\"меч\" in inventory</code>."},
        ],
        "quiz": [
            {"question": "Как добавить элемент в конец списка?",
             "options": ["lst.add(x)", "lst.append(x)", "lst.push(x)", "lst.insert(x)"], "answer": 1,
             "explanation": "append() добавляет элемент в конец."},
            {"question": "Что выведет код?", "code": "nums = [1, 2, 3]\nnums.append(4)\nprint(len(nums))",
             "options": ["3", "4", "5", "Ошибку"], "answer": 1, "explanation": "После append в списке 4 элемента."},
            {"question": "Что вернёт [x * 2 for x in [1, 2, 3]]?",
             "options": ["[1, 2, 3, 1, 2, 3]", "[2, 4, 6]", "[1, 4, 9]", "12"], "answer": 1,
             "explanation": "Каждый элемент умножается на 2."},
            {"question": "Чем кортеж отличается от списка?",
             "options": ["Он быстрее печатается", "Его нельзя изменить", "Хранит только числа", "Ничем"],
             "answer": 1, "explanation": "Кортеж неизменяемый."},
            {"question": "Что вернёт [5, 3, 8][-1]?", "options": ["5", "3", "8", "Ошибку"], "answer": 2,
             "explanation": "Индекс -1 — последний элемент."},
        ],
        "exercise": {
            "title": "Только чётные",
            "description": "Напишите функцию <code>only_evens(numbers)</code>, которая возвращает новый "
                           "список только из чётных чисел исходного списка, сохраняя порядок.",
            "starter": "def only_evens(numbers):\n    pass\n",
            "hint": "Генератор списка: [n for n in numbers if n % 2 == 0]",
            "solution": 'def only_evens(numbers):\n    return [n for n in numbers if n % 2 == 0]\n',
            "tests": [
                {"call": "only_evens([1, 2, 3, 4, 5, 6])", "expected": "[2, 4, 6]"},
                {"call": "only_evens([1, 3, 5])", "expected": "[]"},
                {"call": "only_evens([])", "expected": "[]"},
                {"call": "only_evens([10, -2, 7, 0])", "expected": "[10, -2, 0]"},
            ],
        },
    },
    # ------------------------------------------------------------------ 7
    {
        "slug": "dictionaries",
        "icon": "📖",
        "title": "Словари и множества",
        "summary": "Пары «ключ — значение», перебор словаря и множества.",
        "theory": [
            {"type": "text", "html": "<p><b>Словарь</b> (dict) хранит пары «ключ: значение». "
             "По ключу значение находится мгновенно.</p>"},
            {"type": "code", "code": 'hero = {"name": "Пайтон", "hp": 100, "level": 3}\nprint(hero["name"])\nhero["hp"] -= 20\nhero["weapon"] = "лук"\nprint(hero)'},
            {"type": "code", "code": 'prices = {"яблоко": 50, "банан": 30}\nfor item, price in prices.items():\n    print(item, "стоит", price)\nprint(prices.get("груша", 0))'},
            {"type": "text", "html": "<p><b>Множество</b> (set) хранит только уникальные значения.</p>"},
            {"type": "code", "code": 'colors = {"red", "green", "red", "blue"}\nprint(colors)\nprint(len(set([1, 1, 2, 3, 3])))'},
            {"type": "tip", "html": "<code>d.get(key, default)</code> не вызывает ошибку, если ключа нет."},
        ],
        "quiz": [
            {"question": "Как получить значение по ключу \"age\" из словаря d?",
             "options": ["d.age", "d[\"age\"]", "d(age)", "d->age"], "answer": 1,
             "explanation": "Значение достаётся по ключу в квадратных скобках."},
            {"question": "Что выведет код?", "code": 'd = {"a": 1}\nd["b"] = 2\nprint(len(d))',
             "options": ["1", "2", "3", "Ошибку"], "answer": 1, "explanation": "Добавлен новый ключ — пар стало две."},
            {"question": "Что вернёт d.get(\"x\", 0), если ключа \"x\" нет?",
             "options": ["None", "0", "Ошибку KeyError", "\"x\""], "answer": 1,
             "explanation": "get возвращает значение по умолчанию."},
            {"question": "Чему равно len({1, 2, 2, 3, 3, 3})?", "options": ["6", "3", "1", "Ошибка"], "answer": 1,
             "explanation": "Множество хранит только уникальные элементы: 1, 2, 3."},
            {"question": "Какой метод возвращает пары ключ-значение?",
             "options": ["keys()", "values()", "items()", "pairs()"], "answer": 2,
             "explanation": "items() отдаёт пары (ключ, значение)."},
        ],
        "exercise": {
            "title": "Счётчик слов",
            "description": "Напишите функцию <code>word_count(text)</code>, которая возвращает словарь: "
                           "ключ — слово в нижнем регистре, значение — сколько раз оно встретилось. "
                           "Слова разделены пробелами.",
            "starter": "def word_count(text):\n    counts = {}\n    # ваш код\n    return counts\n",
            "hint": "for word in text.lower().split(): counts[word] = counts.get(word, 0) + 1",
            "solution": 'def word_count(text):\n    counts = {}\n    for word in text.lower().split():\n        counts[word] = counts.get(word, 0) + 1\n    return counts\n',
            "tests": [
                {"call": 'word_count("кот пёс кот")', "expected": "{'кот': 2, 'пёс': 1}"},
                {"call": 'word_count("Python python PYTHON")', "expected": "{'python': 3}"},
                {"call": 'word_count("")', "expected": "{}"},
            ],
        },
    },
    # ------------------------------------------------------------------ 8
    {
        "slug": "functions",
        "icon": "🧩",
        "title": "Функции",
        "summary": "def, параметры, return и значения по умолчанию.",
        "theory": [
            {"type": "text", "html": "<p><b>Функция</b> — именованный блок кода, который можно вызывать "
             "много раз. Создаётся словом <code>def</code>, результат возвращается через <code>return</code>.</p>"},
            {"type": "code", "code": 'def square(x):\n    return x * x\n\nprint(square(4))\nprint(square(9))'},
            {"type": "text", "html": "<p>Параметрам можно задать <b>значения по умолчанию</b>:</p>"},
            {"type": "code", "code": 'def attack(damage, critical=False):\n    if critical:\n        return damage * 2\n    return damage\n\nprint(attack(10))\nprint(attack(10, critical=True))'},
            {"type": "text", "html": "<p>Функция может вернуть несколько значений сразу — они упакуются в кортеж.</p>"},
            {"type": "code", "code": 'def min_max(numbers):\n    return min(numbers), max(numbers)\n\nlow, high = min_max([4, 9, 1, 7])\nprint(low, high)'},
            {"type": "tip", "html": "Если в функции нет <code>return</code>, она возвращает <code>None</code>."},
        ],
        "quiz": [
            {"question": "Каким словом объявляют функцию?", "options": ["func", "function", "def", "fn"],
             "answer": 2, "explanation": "Функции объявляются ключевым словом def."},
            {"question": "Что выведет код?", "code": "def f(x):\n    return x + 1\n\nprint(f(f(1)))",
             "options": ["2", "3", "1", "Ошибку"], "answer": 1, "explanation": "f(1) = 2, f(2) = 3."},
            {"question": "Что вернёт функция без return?", "options": ["0", "\"\"", "None", "False"],
             "answer": 2, "explanation": "По умолчанию функция возвращает None."},
            {"question": "Что выведет код?", "code": "def hi(name=\"Гость\"):\n    return \"Привет, \" + name\n\nprint(hi())",
             "options": ["Привет, ", "Привет, Гость", "Ошибку", "Привет, name"], "answer": 1,
             "explanation": "Без аргумента используется значение по умолчанию."},
            {"question": "Что делает return?",
             "options": ["Печатает значение", "Завершает функцию и возвращает значение",
                         "Повторяет функцию", "Создаёт переменную"], "answer": 1,
             "explanation": "return завершает функцию и отдаёт результат вызвавшему коду."},
        ],
        "exercise": {
            "title": "Магазин со скидкой",
            "description": "Напишите функцию <code>final_price(price, discount=10)</code>, которая "
                           "возвращает цену после скидки в процентах, округлённую до 2 знаков. "
                           "Если скидка больше 100, считайте её равной 100.",
            "starter": "def final_price(price, discount=10):\n    pass\n",
            "hint": "discount = min(discount, 100); return round(price * (100 - discount) / 100, 2)",
            "solution": 'def final_price(price, discount=10):\n    discount = min(discount, 100)\n    return round(price * (100 - discount) / 100, 2)\n',
            "tests": [
                {"call": "final_price(200)", "expected": "180.0"},
                {"call": "final_price(99, 50)", "expected": "49.5"},
                {"call": "final_price(100, 0)", "expected": "100.0"},
                {"call": "final_price(80, 150)", "expected": "0.0"},
            ],
        },
    },
]

LESSONS_BY_SLUG = {lesson["slug"]: lesson for lesson in LESSONS}
