## Prerequisites

- **Python 3.8+**
- **OpenAI API Key** - Get one from [OpenAI](https://platform.openai.com/api-keys)
- **Playwright browsers** - Will be installed automatically with dependencies

## Setup

1. Create a virtual environment:
```bash
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

2. Install dependencies:
```bash
pip install -r requirement.txt
playwright install
```

3. Create a `.env` file in the root directory and add your OpenAI API key:
```
OPENAI_API_KEY=your_api_key_here
```

## Running the Application

1. First, scrape customer stories:
```bash
python scraper.py
```

2. Then, run the Streamlit app:
```bash
streamlit run app.py
```
