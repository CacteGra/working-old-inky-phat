Old Inky pHAT library from [Pimoroni](https://github.com/pimoroni/inky-phat) has been archived for some time now and is not up to date with requirements and working examples.

Here we make the e-ink screen work with Open Meteo, leaving **open-meteo** library to use **requests** and connect directly to the API. 


## Prerequisites
Install libraries through Inky's new github library (we will still use the old library for our V1 Inky pHAT)

`curl https://get.pimoroni.com/inky | bash`

Install **numpy** library

`sudo apt install python3-numpy`

Install the old **inky-phat** module
`pip3 install inkyphat`

Create a **.env** file and add the following environment variables:
```
TZ='Europe/Paris'
CITY='Bordeaux'
COUNTRYCODE='FR'
COLOUR='red'
```