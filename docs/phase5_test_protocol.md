# P06 – Đợt 5 Test Protocol

## Cài đặt

Python 3.10+; cài dependencies bằng:

```bash
pip install -r requirements.txt
```

## Chạy toàn bộ test

```bash
python -m pytest -q
python -m compileall -q core parser inference explanation services tests scripts
python scripts/run_phase5_validation.py
```

## Phạm vi kiểm thử

1. Parser / validator / MGU / substitution (TV2-14).
2. Forward Chaining one-step, multi-level, fixpoint, duplicate, provenance, cycle và query chuẩn (TV2-15, TV2-16).
3. 12 ticket scenarios, UNKNOWN, loop, depth/step bound và semantics (TV1-13, TV3-11, TV3-12).
4. FC/BC parity, JSON Schema, CLI và issue classification (TV1-14).
5. Benchmark cùng KB/query, latency và peak Python allocations (TV3-13, TV3-14).
6. Lưu JSON/CSV/log để tái lập (TV3-15).

## Giới hạn đo

Benchmark dùng `tracemalloc`, không đo RSS của toàn bộ Python process. Latency là thời gian tường của một lần `InferenceEngine.run` trong môi trường đang chạy; so sánh này mang tính thực nghiệm trên dataset hiện tại, không phải kết quả phổ quát cho mọi dataset/hardware.
