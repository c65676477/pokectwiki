# 포켓위키

포켓몬 도감과 벡터 유사도 검색을 제공하는 FastAPI 웹 애플리케이션입니다.

## 로컬 실행

Python 3.11 이상이 필요합니다.

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000
```

브라우저에서 <http://localhost:8000> 을 엽니다. 첫 실행 시 임베딩 모델을 내려받고 로컬 ChromaDB 인덱스를 생성하므로 초기 구동에 시간이 걸릴 수 있습니다.

## 배포

이 저장소는 애플리케이션 소스 코드입니다. GitHub 저장소만으로는 FastAPI 서버가 실행되지 않으므로, 공개 서비스로 운영하려면 Python 웹 애플리케이션을 지원하는 호스팅 환경에 배포해야 합니다.
# pokectwiki
# pokectwiki
