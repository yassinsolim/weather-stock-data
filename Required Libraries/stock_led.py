import time


def display_percentage_difference(neopixel, percentage_diff):
    # The whole part is shown first, then the two decimals, e.g. 3.47 -> "3." "47".
    # From 10% the whole part fills both digits, so it has no decimal point.

    # Round to two decimal places
    rounded_percentage = round(percentage_diff, 2)

    # Determine color (red for negative, green for positive)
    rgb_color = (255, 0, 0) if rounded_percentage < 0 else (0, 255, 0)

    whole, decimals = "{:.2f}".format(min(abs(rounded_percentage), 99.99)).split('.')
    if len(whole) == 1:
        whole += '.'
    display_pair(neopixel, whole[0], whole[1], rgb_color)
    display_pair(neopixel, decimals[0], decimals[1], rgb_color)


def display_pair(neopixel, left_digit, right_digit, rgb_color):
        # Define the custom layout of LEDs for each digit
    digit_layout = [
            [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12],  # 0
            [1, 2, 11, 12],  # 1
            [1, 2, 3, 4, 7, 8, 9, 10, 13, 14, 15],  # 2
            [1, 2, 3, 4, 9, 10, 11, 12, 13, 14, 15],  # 3
            [1, 2, 5, 6, 11, 12, 13, 14, 15],  # 4
            [3, 4, 5, 6, 9, 10, 11, 12, 13, 14, 15],  # 5
            [3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15],  # 6
            [1, 2, 3, 4, 11, 12],  # 7
            [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15],  # 8
            [1, 2, 3, 4, 5, 6, 9, 10, 11, 12, 13, 14, 15]   # 9
    ]
    neopixel.fill((0, 0, 0))
    for segment in digit_layout[int(left_digit)]:  # Display left digit
        neopixel.set_pixel(segment + 14, rgb_color) # Assuming 15 LEDs offset for the first digit
    if right_digit == '.':
        neopixel.set_pixel(9, rgb_color)  # Display "." which is led #10
    else:
        for segment in digit_layout[int(right_digit)]:  # Display right digit with offset
            neopixel.set_pixel(segment - 1, rgb_color)

    neopixel.show()
    time.sleep(1.5)  # Adjust timing as needed



