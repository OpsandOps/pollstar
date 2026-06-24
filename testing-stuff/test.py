import datetime
# datetime module
import math
from tkinter import NO

x = datetime.datetime.now()
print(f"{x.min} minutes past {x.hour} {x.strftime('%Z')}")
print(f"{x.hour} o'clock")
print(f"{x.strftime('%A')} is the {x.isoweekday()}rd day of the week")
print(f"{x.month}th month of the year is June")
print(f"{x.year} is the current year")


print("=========strftime======")
print(f"1. {x.strftime('%a')}")
print(f"2. {x.strftime('%A')}")



future_date = datetime.datetime.now() + datetime.timedelta(days=30)
print(f"the future date in 30 days from {datetime.datetime.today()} is {future_date}")


print('=======using the math module==============')

import math
x = min(12, 30, 70, 500)
y = max(80, 76, 40, 900)
l = math.log10(20)
f = math.factorial(7)
r = math.radians(60)

print(f"minimum: {x}\nmaximum: {y}")
print(f"logrithm of 20 is {l}")
print(f"factorial: {f}")
print(f"radians: {r}")\


print('=========using JSON module in python=======')
import json 

student_record ='{"name": "phebe", "age": 40, "schoool": "bizmarrow"}' 
print(type(student_record)) #--str

print('==parse json to python using json.loads============')
result = json.loads(student_record)
print(result)
print(type(result))
print('==parse python to get json using json.dumps()=======')

data = ['prosper', 'phebe']
print(type(data)) #--list
output = json.dumps(data)
print(output)
print(type(output))

print(type(json.dumps(False))) #False, false

var = json.dumps({
    "name": "prosper",
    "age": 20
}, indent=6, separators=(', ', ': '), sort_keys=True)

print(var)

print('======using camelcase======')
import camelcase

c = camelcase.CamelCase()

text = "phebe is a student of bizmarrow learning python for backend development"
print(c.hump(text))

print('============using the try except block============')


var = 10 / 0
try:
    print(var)
except NameError:
    print("error here")
except ZeroDivisionError:
    print("zero cannot divide a number")
    