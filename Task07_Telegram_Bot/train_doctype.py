"""Fine-tune a small three-class document classifier from labeled folders.

Expected layout: DATA_ROOT/{train,val}/{inn,passport,snils}/*.jpg
The class order is written beside the model and also copied to config.yaml.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import tensorflow as tf

CLASS_DIRS = ["inn", "passport", "snils"]
IMAGE_SIZE = (224, 224)


def build_model(source_path: Path) -> tf.keras.Model:
    inputs = tf.keras.Input(shape=(*IMAGE_SIZE, 3), name="rgb_0_255")
    if not source_path.is_file():
        raise FileNotFoundError(
            f"Transfer-learning checkpoint not found: {source_path}. "
            "Place the saved Lab06 MobileNetV2 checkpoint there."
        )
    source = tf.keras.models.load_model(source_path, compile=False)
    normalizer = source.get_layer("rescaling")
    base = source.get_layer("mobilenetv2_1.00_224")
    source_dense = source.get_layer("dense")
    base.trainable = False
    x = base(normalizer(inputs), training=False)
    x = tf.keras.layers.GlobalAveragePooling2D(name="document_gap")(x)
    x = tf.keras.layers.Dense(
        source_dense.units,
        activation=source_dense.activation,
        name="transfer_dense",
    )(x)
    x = tf.keras.layers.Dropout(0.2, name="document_dropout")(x)
    outputs = tf.keras.layers.Dense(len(CLASS_DIRS), activation="softmax")(x)
    model = tf.keras.Model(inputs, outputs, name="document_type_mobilenetv2")
    model.get_layer("transfer_dense").set_weights(source_dense.get_weights())
    model.compile(
        optimizer=tf.keras.optimizers.Adam(learning_rate=1e-4),
        loss="sparse_categorical_crossentropy",
        metrics=["accuracy"],
    )
    return model


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", type=Path, required=True)
    parser.add_argument("--out", type=Path, default=Path("models/document_type.keras"))
    parser.add_argument("--epochs", type=int, default=15)
    parser.add_argument("--seed", type=int, default=2473986)
    parser.add_argument("--quality-source", type=Path, default=Path("models/quality_mobilenet_source.keras"))
    parser.add_argument("--results", type=Path, default=Path("results"))
    args = parser.parse_args()
    tf.keras.utils.set_random_seed(args.seed)

    train = tf.keras.utils.image_dataset_from_directory(
        args.data / "train", class_names=CLASS_DIRS, image_size=IMAGE_SIZE,
        batch_size=32, label_mode="int", shuffle=True, seed=args.seed,
    )
    val = tf.keras.utils.image_dataset_from_directory(
        args.data / "val", class_names=CLASS_DIRS, image_size=IMAGE_SIZE,
        batch_size=32, label_mode="int", shuffle=False,
    )
    model = build_model(args.quality_source)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    callbacks = [
        tf.keras.callbacks.EarlyStopping(monitor="val_loss", patience=4, restore_best_weights=True),
        tf.keras.callbacks.ModelCheckpoint(args.out, monitor="val_loss", save_best_only=True),
    ]
    model.fit(train, validation_data=val, epochs=args.epochs, callbacks=callbacks)
    model.save(args.out)
    args.out.with_name("labels.json").write_text(
        json.dumps([name.upper() for name in CLASS_DIRS], indent=2), encoding="utf-8"
    )
    test = tf.keras.utils.image_dataset_from_directory(
        args.data / "test", class_names=CLASS_DIRS, image_size=IMAGE_SIZE,
        batch_size=32, label_mode="int", shuffle=False,
    )
    test_loss, test_accuracy = model.evaluate(test, verbose=0)
    y_true, y_pred, predictions = [], [], []
    for images, labels in test:
        probs = model.predict(images, verbose=0)
        for true_index, row in zip(labels.numpy().tolist(), probs.tolist()):
            predicted_index = max(range(len(row)), key=row.__getitem__)
            y_true.append(true_index)
            y_pred.append(predicted_index)
            predictions.append({
                "true": CLASS_DIRS[true_index].upper(),
                "predicted": CLASS_DIRS[predicted_index].upper(),
                "probabilities": {CLASS_DIRS[i].upper(): round(float(row[i]), 8) for i in range(len(row))},
            })
    confusion = [[sum(t == i and p == j for t, p in zip(y_true, y_pred))
                  for j in range(len(CLASS_DIRS))] for i in range(len(CLASS_DIRS))]
    per_class = {}
    f1_values = []
    for i, name in enumerate(CLASS_DIRS):
        tp = confusion[i][i]
        fp = sum(confusion[row][i] for row in range(len(CLASS_DIRS)) if row != i)
        fn = sum(confusion[i][col] for col in range(len(CLASS_DIRS)) if col != i)
        precision = tp / (tp + fp) if tp + fp else 0.0
        recall = tp / (tp + fn) if tp + fn else 0.0
        f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
        per_class[name.upper()] = {"precision": precision, "recall": recall, "f1": f1}
        f1_values.append(f1)
    args.results.mkdir(parents=True, exist_ok=True)
    (args.results / "doctype_test_metrics.json").write_text(json.dumps({
        "n": len(y_true), "accuracy": float(test_accuracy), "loss": float(test_loss),
        "macro_f1": sum(f1_values) / len(f1_values), "per_class": per_class,
        "confusion_matrix": confusion,
    }, indent=2), encoding="utf-8")
    (args.results / "predictions.json").write_text(json.dumps(predictions, indent=2), encoding="utf-8")
    print(f"Saved model: {args.out}")
    print(f"Saved labels: {args.out.with_name('labels.json')}")


if __name__ == "__main__":
    main()
