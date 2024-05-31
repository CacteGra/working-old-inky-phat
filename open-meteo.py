import os
from dotenv import load_dotenv

import subprocess
import json
from dateutil.parser import parse
from datetime import datetime
import pytz
import time

import glob
from PIL import Image, ImageFont

import geocoder

import inkyphat

def get_coords(address):
    g = geocoder.arcgis(address)
    coords = g.latlng
    return coords

def get_meteo(latittude, longitude):

    utcmoment_naive = datetime.utcnow()
    utcmoment = utcmoment_naive.replace(tzinfo=pytz.utc)
    localDatetime = utcmoment.astimezone(pytz.timezone((TZ)))
    d = localDatetime.time()
    h = d.hour

    next_day = False

    if d.hour > 21:
        next_day = True
        url = f'https://api.open-meteo.com/v1/forecast?latitude={lattitude}&longitude={longitude}&hourly=temperature_2m,weather_code,wind_speed_10m&timezone=auto&forecast_days=2'
    else:
        url = f'https://api.open-meteo.com/v1/forecast?latitude={lattitude}&longitude={longitude}&hourly=temperature_2m,weather_code,wind_speed_10m&timezone=auto&forecast_days=1'
    session = requests.Session()
    adapter = requests.adapters.HTTPAdapter(max_retries=3)
    session.mount('http://', adapter)
    session.mount('https://', adapter)
    while True:
        try:
            response = session.get(url)
            break
        except requests.exceptions.ConnectionError:
            time.sleep(3601)
            continue
    return response, next_day, h

load_dotenv()

TZ = os.getenv('TZ')
CITY = os.getenv('CITY')
COUNTRYCODE = os.getenv('COUNTRYCODE')
WARNING_TEMP = 25.0
colour = os.getenv('COLOUR')

location_string = "{city}, {countrycode}".format(city=CITY, countrycode=COUNTRYCODE)
while True:
    try:
        coords = get_coords(location_string)
        lattitude, longitude = coords[0], coords[1]
        break
    except TypeError:
        sleep(3601)
        continue
dct, next_day, h = get_meteo(lattitude, longitude)

hourly_temperature_2m = dct['hourly']['temperature_2m']
hourly_wind_speed_10m = dct['hourly']['wind_speed_10m']
hourly_weather_code = dct['hourly']['weather_code']

font = ImageFont.truetype(inkyphat.fonts.FredokaOne, 18)

inkyphat.set_image("resources/backdrop.png")

inkyphat.line((169, 58, 169, 58), 2) # Red seaweed pixel :D

hours = []

for date_and_time in dct['hourly']['time']:
    hours.append(parse(date_and_time).hour)

n = -1
good_day = 0

weather_dict_list = []

for hour in hours:
    if next_day:
        if hour == 7:
            good_day += 1
        if good_day >= 2 and  7 <= hour <= 21:
            weather_dict = { 'hour': hour, 'temp': hourly_temperature_2m[n], 'wind': hourly_wind_speed_10m[n], 'weather_code': hourly_weather_code[n]}
            weather_dict_list.append(weather_dict)
    elif not next_day and h <= 7 <= hour:
        weather_dict = { 'hour': hour, 'temp': hourly_temperature_2m[n], 'wind': hourly_wind_speed_10m[n], 'weather_code': hourly_weather_code[n]}
        weather_dict_list.append(weather_dict)

    elif not next_day and 7 <= hour <= 21 and h <= 21:
        print(hour)
        weather_dict = { 'hour': hour, 'temp': hourly_temperature_2m[n], 'wind': hourly_wind_speed_10m[n], 'weather_code': hourly_weather_code[n]}
        weather_dict_list.append(weather_dict)

    n += 1

inkyphat.set_colour(colour)

inkyphat.set_border(inkyphat.BLACK)

x = 0
y = 0

icon_map = {
    "snow": [71, 73, 75, 77, 85, 86],
    "rain": [51, 53, 55, 56, 57, 61, 63, 65, 66, 67, 80, 81, 82],
    "cloud": [1, 2, 3, 45, 48],
    "sun": [0],
    "storm": [95, 96, 99],
    "wind": []
}

icons = {}
masks = {}
weather_icon = None

# Load our icon files and generate masks
for icon in glob.glob("inky-phat/examples/resources/icon-*.png"):
    icon_name = icon.split("icon-")[1].replace(".png", "")
    icon_image = Image.open(icon)
    icons[icon_name] = icon_image
    masks[icon_name] = inkyphat.create_mask(icon_image)

for weather_hour in weather_dict_list:
    inkyphat.text((x+10, y), u"{0}".format(weather_hour['hour']), inkyphat.WHITE if weather_hour['temp'] < WARNING_TEMP else inkyphat.RED, font=font)
    inkyphat.text((x+10, y+18), u"{:.0f}°".format(weather_hour['temp']), inkyphat.WHITE if weather_hour['temp'] < WARNING_TEMP else inkyphat.RED, font=font)
    inkyphat.text((x, y+40), "W ", inkyphat.WHITE, font=font)
    inkyphat.text((x+20, y+40), "{:.0f}".format(weather_hour['wind']), inkyphat.WHITE, font=font)
    for icon in icon_map:
        if weather_hour['weather_code'] in icon_map[icon]:
            weather_icon = icon
            break
    if weather_icon is not None:
        inkyphat.paste(icons[weather_icon], (x, y+50), masks[weather_icon])
    else:
        inkyphat.text((x, y+50), "?", inkyphat.RED, font=font)
    x += 40
    if x >= 192:
        break
        x = 0
        y = 100

inkyphat.show()
