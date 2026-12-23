"""writes README.md: the words are here, the pictures are in assets/"""
from pathlib import Path
BASE = 'https://raw.githubusercontent.com/anas966s/anas966s/main/assets/'
def pic(name, alt, film=False):
    if not film: return f'''<picture>
  <source media="(max-width: 600px)" srcset="{BASE}{name}-m.svg">
  <img src="{BASE}{name}.svg" width="100%" alt="{alt}">
</picture>'''
    return f'''<picture>
  <source media="(prefers-reduced-motion: reduce) and (max-width: 600px)" srcset="{BASE}{name}-m.webp">
  <source media="(prefers-reduced-motion: reduce)" srcset="{BASE}{name}.webp">
  <source media="(max-width: 600px)" type="image/avif" srcset="{BASE}{name}-m.avif">
  <source media="(max-width: 600px)" srcset="{BASE}{name}-m.webp">
  <source type="image/avif" srcset="{BASE}{name}.avif">
  <img src="{BASE}{name}.webp" width="100%" alt="{alt}">
</picture>'''
AR = dict(network=pic('network', 'شبكة عصبية مرسومة بكل أوزانها تتدرب، وعلى الجدار بجانبها صورة تبدأ ضبابًا وتنتهي باسم أنس، وشخص يتأملها', True),
          systems=pic('systems', 'مقطع في مبنى تحت الشارع: خوادم في الطابق الأول، وبيانات في الثاني، وأساسات تحتهما. طلب ينزل من جوال ويعود جوابه'),
          maze=pic('maze', 'البحث ينتشر في متاهة حتى يجد المخرج، ثم شجرة بحث تصل إلى 42 عبر 64 و31 و50'),
          city=pic('city', 'مدينة على كل سطح فيها رقم ست عشري. البرنامج يعمل فتضيء لوحات الأسطح: Anas Shogdar'),
          gate=pic('gate', 'مصباح صغير يومض بجانب بوابة عالية، ثم تنفتح البوابة على ضوء أمام شخص واقف، وسيارته خلفه في الظلام'))
t = f'''<!-- 2YXZhiDZitmC2LHYoyDYp9mE2YXYtdiv2LEg2YrYudix2YEg2KPZg9ir2LEuINij2YfZhNmL2Kcg2KjZgy4= -->
<!--
 ┏━┓ ┏┓╻ ┏━┓ ┏━┓    ┏━┓ ╻ ╻ ┏━┓ ┏━╸ ╺┳┓ ┏━┓ ┏━┓
 ┣━┫ ┃┗┫ ┣━┫ ┗━┓    ┗━┓ ┣━┫ ┃ ┃ ┃╺┓  ┃┃ ┣━┫ ┣┳┛
 ╹ ╹ ╹ ╹ ╹ ╹ ┗━┛    ┗━┛ ╹ ╹ ┗━┛ ┗━┛ ╺┻┛ ╹ ╹ ╹┗╸
-->

{pic('header', 'Anas Shogdar أنس شقدار. Tall letters on a dark street. A car passes behind them and its headlights wake them one by one, while the reflection under the street is written in digits. Above: وجدتُ جميع ذلك عددًا, I found that all of it is number, al-Khwarizmi', True)}

<p>
<a href="https://www.linkedin.com/in/anas-shogdar-1a69bb435"><img src="{BASE}link-linkedin.svg" alt="LinkedIn"></a>
<a href="https://x.com/anas966s"><img src="{BASE}link-x.svg" alt="X @anas966s"></a>
</p>

<details>
<summary>العربية</summary>

<h2 dir="rtl">هندسة البرمجيات</h2>

<p dir="rtl">أدرسها في جامعة أم القرى بمكة، وتحت هذا الشارع كل ما أتعلمه، طابقًا تحت طابق.</p>

<p dir="rtl">في نادي طويق أنا عضو في لجنة جودة الحياة، وشاركت في تنظيم حفل التدشين، وأكملت مساري البرمجة والدرونز في معسكر مسار القمة. وفي نادي الحاسب أنا عضو في اللجنة العلمية ولجنة جودة الحياة.</p>

<h2 dir="rtl">الذكاء الاصطناعي</h2>

<p dir="rtl">مقدمة في الذكاء الاصطناعي بالجامعة، والذكاء التوليدي مع IBM SkillsBuild، وPathy AI. ومشروعي FairCode AI عن التحيّز في الخوارزميات.</p>

{AR['network']}

<p dir="rtl"><sub>على الجدار: شبكة من 6,289 وزنًا تتعلم كتابة اسمي.</sub></p>

<h2 dir="rtl">بناء الأنظمة</h2>

<p dir="rtl">تركيزي على الأنظمة الخلفية والتطبيقات: Python، وJavaScript من أكاديمية حسوب، وSupabase، وGit، فوق أساس من هندسة المتطلبات وأسس هندسة البرمجيات. وأطوّر فكرة معسكر تفاعلي في إدارة المخاطر.</p>

{AR['systems']}

<h2 dir="rtl">الخوارزميات</h2>

<p dir="rtl">هياكل البيانات والخوارزميات، والهياكل المتقطعة التي تقوم عليها.</p>

{AR['maze']}

<p dir="rtl"><sub>البحث بالعرض يخرج من المتاهة في 234 خطوة، والشجرة تصل إلى 42 في أربع.</sub></p>

<h2 dir="rtl">لغة الآلة</h2>

<p dir="rtl">لغة التجميع MIPS: مسجلات وذاكرة واستدعاءات نظام.</p>

{AR['city']}

<p dir="rtl"><sub>هذه الأرقام نفسها على أسطح المدينة. شغّلها تطبع اسمي.</sub></p>

<h2 dir="rtl">الجذر</h2>

<p dir="rtl">لتحمي نظامًا لا بد أن تعرفه طابقًا طابقًا. هدفي ماجستير في الأمن السيبراني، ثم العمل فيه مهندسًا.</p>

{AR['gate']}

</details>

```kdl
anas@uqu-dev:~$ tree -d
.
└── ai
    └── systems
        └── algorithms
            └── machine
                └── root  [error opening dir]

anas@uqu-dev:~$ cat README.md
```

## Software engineering

I study it at Umm Al-Qura University in Makkah. Under this street is what I’m learning, one floor at a time.

At the Tuwaiq Club I’m on the Quality of Life committee, helped run the launch, and finished the programming and drones tracks of its Al-Qimmah camp. At the Computing Club I’m a member of the Scientific and Quality of Life committees.

```kdl
anas@uqu-dev:~$ cd ai
```

## Artificial intelligence

Intro to AI at university, generative AI with IBM SkillsBuild, and Pathy AI. My project FairCode AI is about bias in algorithms.

{pic('network', 'Every weight of a small neural network, drawn as a thread of light while it trains. On the wall beside it a picture goes from fog to the name أنس, and someone is watching.', True)}

> <samp>On the wall: a network of 6,289 weights learning to write my name.</samp>

```kdl
anas@uqu-dev:ai$ cd systems
```

## Building systems

My focus is backend and apps: Python, JavaScript from Hsoub Academy, Supabase and Git, on a base of requirements engineering and software engineering foundations. I’m also shaping an interactive bootcamp on risk management.

{pic('systems', 'A section through a building under a street: servers on the first floor down, data on the second, foundations below. A request goes down from a phone and its answer comes back.')}

```kdl
anas@uqu-dev:systems$ cd algorithms
```

## Algorithms

Data structures and algorithms, and the discrete structures under them.

{pic('maze', 'Breadth-first search floods a maze until it reaches the exit and draws the way out, then a search tree finds 42 through 64, 31 and 50.')}

> <samp>Breadth-first search leaves this maze in 234 steps. The tree finds 42 in four.</samp>

```kdl
anas@uqu-dev:algorithms$ cd machine
```

## Machine code

MIPS assembly: registers, memory, system calls.

{pic('city', 'A city with one hexadecimal digit on every roof: 24020004 3c041001 0000000c 2402000a 0000000c 416e6173 2053686f 67646172. The program runs, and the signs on the roofs light up: Anas Shogdar.')}

> <samp>These are the digits on the city’s roofs. Run them and they print my name.</samp>

```kdl
anas@uqu-dev:machine$ spim -f name.s | tail -1
Anas Shogdar
anas@uqu-dev:machine$ cd root
bash: cd: root: Permission denied
anas@uqu-dev:machine$ sudo -i
root@uqu-dev:~# ls
fsociety00.dat  root.txt
root@uqu-dev:~# cat root.txt
```

## Root

To protect a system you have to know every floor of it. My goal is a master’s in cybersecurity, then work as a cybersecurity engineer.

{pic('gate', 'A small lamp blinks beside a tall gate. Then the gate opens and light falls on someone standing in front of it, with a car waiting in the dark.')}

<details>
<summary>ثلاث رسائل مخفية في الصفحة / Three hidden messages</summary>

<p dir="rtl">١. المدينة من فوق مكتوبة بأرقام، والأرقام برنامج. <a href="{BASE}city-map.jpg">هذه خريطتها كاملة</a>.<br>٢. في آخر طابق مصباح بجانب البوابة لا يومض عبثًا.<br>٣. الثالثة لا تراها في الصفحة. اقرأ مصدرها.</p>

<p dir="ltr">1. From above, the city is written in digits, and the digits are a program. <a href="{BASE}city-map.jpg">Here is the full map</a>.<br>2. On the last floor, one lamp beside the gate isn’t blinking at random.<br>3. You can’t see the third one on the page. Read its source.</p>

<details>
<summary>الحل / Answers</summary>

1. MIPS32, big endian: `24020004 3c041001 0000000c 2402000a 0000000c`, then the text `416e6173 2053686f 67646172`. It prints `Anas Shogdar`.
2. Morse code: `ONE`. The sentence on the roof goes on: «ووجدت جميع الأعداد إنما تركبت من الواحد», all numbers are made of one. The gate opens when the lamp has said it.
3. The comment on the first line of `README.md`, in base64: «من يقرأ المصدر يعرف أكثر. أهلًا بك.»

</details>

</details>
'''
(Path(__file__).resolve().parent.parent / 'README.md').write_text(t)
