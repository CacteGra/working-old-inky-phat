import os
from dotenv import load_dotenv

import openmeteo_requests

import requests_cache
import pandas as pd
from retry_requests import retry

from datetime import datetime
import pytz
import time

import glob
import sys
from PIL import Image, ImageFont

import geocoder

import inkyphat

def get_coords(address):
    g = geocoder.arcgis(address)
    coords = g.latlng
    return coords

load_dotenv()

CITY = os.getenv('CITY')
COUNTRYCODE = os.getenv('COUNTRYCODE')
WARNING_TEMP = 25.0

location_string = "{city}, {countrycode}".format(city=CITY, countrycode=COUNTRYCODE)
coords = get_coords(address)

# Setup the Open-Meteo API client with cache and retry on error
cache_session = requests_cache.CachedSession('.cache', expire_after = 3600)
retry_session = retry(cache_session, retries = 5, backoff_factor = 0.2)
openmeteo = openmeteo_requests.Client(session = retry_session)

# Make sure all required weather variables are listed here
# The order of variables in hourly or daily is important to assign them correctly below
url = "https://api.open-meteo.com/v1/forecast"
params = {
	"latitude": coords[0],
	"longitude": coords[1],
	"hourly": ["temperature_2m", "weather_code", "wind_speed_10m"],
    "timezone": "GMT",
	"forecast_days": 1
}
responses = openmeteo.weather_api(url, params=params)

# Process first location. Add a for-loop for multiple locations or weather models
response = responses[0]
print(f"Coordinates {response.Latitude()}°N {response.Longitude()}°E")
print(f"Elevation {response.Elevation()} m asl")
print(f"Timezone {response.Timezone()} {response.TimezoneAbbreviation()}")
print(f"Timezone difference to GMT+0 {response.UtcOffsetSeconds()} s")

# Process hourly data. The order of variables needs to be the same as requested.
hourly = response.Hourly()
hourly_temperature_2m = hourly.Variables(0).ValuesAsNumpy()
hourly_weather_code = hourly.Variables(1).ValuesAsNumpy()
hourly_wind_speed_10m = hourly.Variables(2).ValuesAsNumpy()

hourly_data = {"date": pd.date_range(
	start = pd.to_datetime(hourly.Time(), unit = "s", utc = True),
	end = pd.to_datetime(hourly.TimeEnd(), unit = "s", utc = True),
	freq = pd.Timedelta(seconds = hourly.Interval()),
	inclusive = "left"
)}
hourly_data["temperature_2m"] = hourly_temperature_2m
hourly_data["weather_code"] = hourly_weather_code
hourly_data["wind_speed_10m"] = hourly_wind_speed_10m

print(len(hourly_data["temperature_2m"]))
print(len(hourly_data["wind_speed_10m"]))
print(hourly_data["date"])
print(hourly_temperature_2m[0])

font = ImageFont.truetype(inkyphat.fonts.FredokaOne, 18)

inkyphat.set_image("resources/backdrop.png")


inkyphat.line((169, 58, 169, 58), 2) # Red seaweed pixel :D

n = -1
x = 0
y = 0

utcmoment_naive = datetime.utcnow()
utcmoment = utcmoment_naive.replace(tzinfo=pytz.utc)
localDatetime = utcmoment.astimezone(pytz.timezone((time.tzname)[0]))
d = localDatetime.time()
h = d.hour

next_day = False

if d.hour > 21:
    next_day = True

good_day = 0

weather_dict_list = []

for hour in hourly_data["date"].hour:
    if next_day:
        if hour == 7:
            good_day += 1
        if good_day >= 2 and hour > 7:
            weather_dict = { 'hour': hour, 'temp': hourly_data["temperature_2m"][n], 'wind': hourly_data["wind_speed_10m"][n]}
            weather_dict_list.append(weather_dict)

    elif not next_day and hour >= 7:
        print(hour)
        weather_dict = { 'hour': hour, 'temp': hourly_data["temperature_2m"][n], 'wind': hourly_data["wind_speed_10m"][n]}
        weather_dict_list.append(weather_dict)

    n += 1

print(weather_dict_list)

if len(sys.argv) < 2:
    print("""Usage: {} <colour>
       Valid colours: red, yellow, black
""".format(sys.argv[0]))
    sys.exit(0)

colour = sys.argv[1]

try:
    inkyphat.set_colour(colour)
except ValueError:
    print('Invalid colour "{}" for V{}\n'.format(colour, inkyphat.get_version()))
    if inkyphat.get_version() == 2:
        sys.exit(1)
    print('Defaulting to "red"')

inkyphat.set_border(inkyphat.BLACK)

x = 0
y = 0

# Load our icon files and generate masks
for icon in glob.glob("examples/resources/icon-*.png"):
    icon_name = icon.split("icon-")[1].replace(".png", "")
    icon_image = Image.open(icon)
    icons[icon_name] = icon_image
    masks[icon_name] = inkyphat.create_mask(icon_image)

for weather_hour in weather_dict_list:
    inkyphat.text((x, y), "T", inkyphat.WHITE, font=font)
    inkyphat.text((x+20, y), u"{:.1f}°".format(temperature), inkyphat.WHITE if temperature < WARNING_TEMP else inkyphat.RED, font=font)
    inkyphat.text((x, y+20), "W ", inkyphat.WHITE, font=font)
    inkyphat.text((x+20, y+20), "{}".format(windspeed), inkyphat.WHITE, font=font)
    if weather_icon is not None:
        inkyphat.paste(icons[weather_icon], (x, y+=20), masks[weather_icon])
    else:
        inkyphat.text((x, y+=20), "?", inkyphat.RED, font=font)
    x += 20
    if x >= 192:
        x = 0
        y = 60