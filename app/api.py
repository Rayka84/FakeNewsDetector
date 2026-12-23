from fastapi import FastAPI
from pydantic import BaseModel
from src.predict import predict_news
app = FastAPI(title='Fake News Detector')

class NewsInput(BaseModel):
    title: str = ''
    text: str = ''
    source: str | None = None

@app.post('/predict')
def predict(news: NewsInput):
    return predict_news(news.title, news.text, news.source)
