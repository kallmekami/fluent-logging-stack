FROM python:3.14-slim
RUN pip install flask requests
COPY weather-app.py /weather-app.py  
CMD ["python","weather-app.py" ]
