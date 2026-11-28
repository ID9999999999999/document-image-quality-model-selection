"""Regression tests for rotation retry policy (controlled predictor outputs)."""
import pytest
from PIL import Image
from runtime_openvino import classify_with_orientation_retry

@pytest.mark.parametrize("outputs,expected",[
    ([("PASSPORT",.6169),("INN",.9872),("INN",.8834),("PASSPORT",.8512)],("INN",.9872)),
    ([("PASSPORT",.8521),("INN",.8790),("INN",.9861),("PASSPORT",.6289)],("INN",.9861)),
    ([("PASSPORT",.6124),("INN",.9864),("INN",.8786),("PASSPORT",.8485)],("INN",.9864)),
    ([("SNILS",.99)],("SNILS",.99)),
    ([("INN",.88),("PASSPORT",.91),("SNILS",.87),("INN",.89)],("INN",.88)),
    ([("PASSPORT",.65),("SNILS",.89),("INN",.80),("PASSPORT",.75)],("PASSPORT",.65)),
])
def test_orientation_policy(outputs, expected):
    calls = []
    def predict(image):
        calls.append(image.size)
        return outputs[len(calls)-1]
    result = classify_with_orientation_retry(Image.new("RGB",(40,20)), predict)
    assert result == expected
    assert len(calls) == len(outputs)
    if len(calls) == 4:
        assert calls == [(40,20),(20,40),(20,40),(40,20)]
