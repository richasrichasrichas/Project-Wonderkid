FROM python:3.12-slim

WORKDIR /app

# Core deps only — the KivyMD GUI (requirements-gui.txt) needs a real
# display and isn't meant to run in this container; HF NER (requirements-nlp.txt)
# is a multi-GB extra only needed for --hf-clean.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY src ./src

RUN useradd --create-home --uid 1000 wonderkid && \
    mkdir -p /app/output && chown -R wonderkid:wonderkid /app
USER wonderkid

ENTRYPOINT ["python", "-m", "src.cli"]
CMD ["--help"]
