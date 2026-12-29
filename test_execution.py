from execution import ExponentialExecution

execution = ExponentialExecution()

for distance in range(0, 101, 5):
    probability = execution.fill_probability(
        100000 - distance, 100000
    )

    print(f"Distance: {distance:3} | Probability: {probability:.4%}")