# Dataset and model notes (the chatbot reads this file)

## Task
Binary image classification of waste photos:
- Organic (class 0): food scraps, peels, leaves -> wet / compost bin
- Recyclable (class 1): plastic, paper, metal, glass -> dry recycling bin

## Dataset (from the training notebook)
- Two folders of photos: organic and recyclable. 24,705 images in total.
- Random split with seed 123: 80% train (19,764 images), 10% validation (2,470), 10% test (2,471).
- Test set: 1,388 organic images (56%) and 1,083 recyclable images (44%), so classes are slightly imbalanced.
- Images are resized to 128x128 RGB for the model.

## Model
- Keras CNN: Rescaling(1/255), 4 convolution blocks (32, 96, 256, 512 filters, 3x3, ReLU, max pooling),
  global average pooling, Dense(256), Dropout(0.2), one sigmoid output.
- Trained with random flip, rotation and zoom augmentation, Adam, binary cross-entropy,
  early stopping on validation accuracy (patience 3).
- Output < 0.5 -> Organic, output >= 0.5 -> Recyclable.
- The model only knows two classes, so it always answers one of them, even for unrelated photos.

## Test results (2,471 images)
- Accuracy: 91%, loss 0.2675.
- Organic: precision 0.91, recall 0.94, F1 0.92.
- Recyclable: precision 0.91, recall 0.88, F1 0.89.
- Weak spot: about 12% of recyclable items are wrongly called organic.

## Tips for the user
- Photograph one item at a time on a plain background with good light.
- Confidence below 70% means the model is unsure: check your local bin rules.
- Mixed, dirty, or unusual items are the most likely to be misclassified.
