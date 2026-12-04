THRESHOLD_USD = 5.00
HOURLY_RATE = 0.0104   # t3.micro on-demand, approx.
HOURS_RUN = 1.0        # hours the server ran this month (edit to test)

estimated = round(HOURLY_RATE * HOURS_RUN, 4)
state = "ALARM" if estimated >= THRESHOLD_USD else "OK"
print(f"Billing alarm 'coldstart-billing-5usd' | Estimated charges: ${estimated} | Threshold: ${THRESHOLD_USD} | State: {state}")