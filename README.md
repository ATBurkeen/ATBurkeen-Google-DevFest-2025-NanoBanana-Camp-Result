# 商务印书馆第五印刷所数字展

基于 FastAPI 和 Google Gemini 3 Pro 的上海海派文化遗址展示网站。

## 功能

- 历史资料展示：展示商务印书馆第五印刷所的历史图片和文字资料
- AI 图像生成：使用 OpenRouter 接入 Google Gemini 3 Pro 生成历史场景图像
- 响应式设计：适配不同设备的浏览体验

## 安装

```python
python -m pip install -r requirements.txt
```

## 使用

1. 启动服务：
```python
python main.py
```

2. 访问 `http://127.0.0.1:8000`

3. 在网页的 "AI重现" 部分输入您的 OpenRouter API Key，然后输入提示词生成图像

## API Key 获取

访问 [OpenRouter](https://openrouter.ai/) 注册账号并获取 API Key。

## 技术栈

- FastAPI：Web 框架
- OpenAI Python SDK：调用 OpenRouter API
- Tailwind CSS：样式框架
- Swiper.js：图片轮播组件

