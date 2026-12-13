import pandas as pd

def test_pandas_dataframe():
    # Arrange
    bookings = pd.DataFrame({
        "adults": [2, 1, 2],
        "children": [1, 0, 2],
        "babies": [1, 0, 0]
    })

    # Act
    total_guests = bookings.sum(axis=1)

    # Assert
    assert total_guests.tolist() == [4, 1, 4]
