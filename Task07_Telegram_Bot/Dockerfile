FROM python:3.12-slim AS exporter
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 CUDA_VISIBLE_DEVICES=-1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 TF_NUM_INTRAOP_THREADS=1 TF_NUM_INTEROP_THREADS=1 NUMEXPR_MAX_THREADS=1
WORKDIR /app
COPY requirements.txt requirements-runtime.txt ./
RUN apt-get update && apt-get install -y --no-install-recommends libgl1 libglib2.0-0 libxcb1 libsm6 libxext6 libxrender1 libgomp1 && rm -rf /var/lib/apt/lists/* \
    && pip install --no-cache-dir --index-url https://download.pytorch.org/whl/cpu torch==2.6.0+cpu torchvision==0.21.0+cpu \
    && pip install --no-cache-dir -r requirements.txt -r requirements-runtime.txt
COPY . .
RUN python export_openvino.py quality && python export_openvino.py doctype
RUN python -m pytest -q tests

FROM python:3.12-slim AS runtime
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 NUMEXPR_MAX_THREADS=1 PIPELINE_CONFIG=config.openvino.yaml DOCUCHECK_EAGER=1
WORKDIR /app
COPY requirements-runtime.txt .
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 && rm -rf /var/lib/apt/lists/* \
    && pip install --no-cache-dir -r requirements-runtime.txt
COPY --from=exporter /app/optimized ./optimized
COPY pipeline.py runtime_openvino.py webapp.py config.openvino.yaml web_entrypoint.sh ./
# Render still sets PIPELINE_CONFIG=config.yaml; use the optimized configuration at that path too.
COPY config.openvino.yaml ./config.yaml
COPY static ./static
COPY templates ./templates
RUN PIPELINE_CONFIG=config.yaml python -c "from webapp import app; import io; from PIL import Image; c=app.test_client(); assert c.get('/health').status_code == 200; b=io.BytesIO(); Image.new('RGB',(224,224),'white').save(b,format='PNG'); b.seek(0); r=c.post('/api/analyze',data={'file':(b,'smoke.png')}); assert r.status_code==200 and r.json['status'] in ('accepted','rejected'),r.json; print('RUNTIME_SMOKE_OK',r.json['latency_ms'])"
COPY verify_release.py ./
RUN python verify_release.py --output /tmp/openvino_verification
CMD ["sh", "web_entrypoint.sh"]
