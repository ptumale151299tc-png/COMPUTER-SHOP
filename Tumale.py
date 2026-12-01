import csv
import datetime
import json
import os

CSV_FILE = "products.csv"
INVENTORY_FILE = "inventory.json"
TRANSACTIONS_FILE = "transactions.json"


def create_initial_csv():
    """Creates products.csv with default records if it doesn't exist."""
    initial_data = [
        ["product_id", "product_name", "price", "stock"],
        ["P001", "Keyboard", 750, 15],
        ["P002", "Mouse", 450, 20],
        ["P003", "Monitor", 5500, 8],
        ["P004", "Headset", 1200, 10],
        ["P005", "Webcam", 1500, 5],
        ["P006", "USB Cable", 150, 30],
    ]

    with open(CSV_FILE, "w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerows(initial_data)


def load_inventory():
    """Loads inventory from JSON or CSV."""
    if os.path.exists(INVENTORY_FILE):
        with open(INVENTORY_FILE, "r", encoding="utf-8") as file:
            return json.load(file)

    if not os.path.exists(CSV_FILE):
        create_initial_csv()

    inventory = []

    with open(CSV_FILE, "r", encoding="utf-8") as file:
        reader = csv.DictReader(file)

        for row in reader:
            inventory.append({
                "product_id": row["product_id"].strip(),
                "product_name": row["product_name"].strip(),
                "price": float(row["price"]),
                "stock": int(row["stock"]),
            })

    save_inventory(inventory)
    return inventory


def save_inventory(inventory):
    """Saves inventory to JSON."""
    with open(INVENTORY_FILE, "w", encoding="utf-8") as file:
        json.dump(inventory, file, indent=4)


def load_transactions():
    """Loads past transactions."""
    if os.path.exists(TRANSACTIONS_FILE):
        with open(TRANSACTIONS_FILE, "r", encoding="utf-8") as file:
            return json.load(file)

    return []


def save_transactions(transactions):
    """Saves transactions to JSON."""
    with open(TRANSACTIONS_FILE, "w", encoding="utf-8") as file:
        json.dump(transactions, file, indent=4)


def display_products(inventory):
    """Displays all products."""
    print("\n" + "=" * 52)
    print(f"{'ID':<8} {'Product Name':<18} {'Price (₱)':<14} {'Stock':<8}")
    print("-" * 52)

    for item in inventory:
        print(
            f"{item['product_id']:<8} "
            f"{item['product_name']:<18} "
            f"₱{item['price']:<13,.2f} "
            f"{item['stock']:<8}"
        )

    print("=" * 52)


def calculate_discount(subtotal):
    """Calculates discount based on subtotal."""
    if subtotal >= 10000:
        rate = 0.15
    elif subtotal >= 5000:
        rate = 0.10
    elif subtotal >= 2000:
        rate = 0.05
    else:
        rate = 0.00

    return rate, subtotal * rate


def print_receipt(transaction):
    """Prints a formatted receipt."""
    print("\n" + "*" * 52)
    print("           COMPUTER ACCESSORIES STORE")
    print("                 OFFICIAL RECEIPT")
    print("*" * 52)

    print(f"Transaction ID : {transaction['transaction_id']}")
    print(f"Date & Time    : {transaction['timestamp']}")

    print("-" * 52)
    print(f"{'Item':<18} {'Qty':<6} {'Price':<12} {'Total':<12}")
    print("-" * 52)

    for item in transaction["items"]:
        print(
            f"{item['product_name']:<18} "
            f"{item['quantity']:<6} "
            f"₱{item['unit_price']:<11,.2f} "
            f"₱{item['line_total']:<11,.2f}"
        )

    print("-" * 52)

    # Corrected receipt calculations and dictionary keys
    print(f"{'Subtotal:':<36} ₱{transaction['subtotal']:,.2f}")

    discount_rate = int(transaction["discount_rate"] * 100)
    discount_label = f"Discount ({discount_rate}%):"

    print(
        f"{discount_label:<36} "
        f"-₱{transaction['discount_amount']:,.2f}"
    )

    print(f"{'FINAL TOTAL:':<36} ₱{transaction['final_total']:,.2f}")

    print("*" * 52 + "\n")


def process_order(inventory, transactions):
    """Handles customer purchases with validation."""
    cart = []

    pending_deductions = {
        item["product_id"]: 0 for item in inventory
    }

    while True:
        display_products(inventory)

        prod_id = input(
            "\nEnter Product ID to add to cart "
            "(DONE to checkout / CANCEL to abort): "
        ).strip().upper()

        if prod_id == "CANCEL":
            print("Order cancelled. Returning to main menu.")
            return

        if prod_id == "DONE":
            if not cart:
                print("Your cart is empty. Add at least one product.")
                continue
            break

        try:
            product = next(
                (item for item in inventory
                 if item["product_id"] == prod_id),
                None
            )

            if product is None:
                raise ValueError(
                    f"Product ID '{prod_id}' does not exist."
                )

            available_stock = (
                product["stock"] - pending_deductions[prod_id]
            )

            if available_stock <= 0:
                raise ValueError(
                    f"{product['product_name']} is out of stock."
                )

            qty_input = input(
                f"Enter quantity for {product['product_name']} "
                f"(Available: {available_stock}): "
            ).strip()

            if not qty_input.isdigit():
                raise ValueError(
                    "Quantity must be a positive whole number."
                )

            quantity = int(qty_input)

            if quantity <= 0:
                raise ValueError(
                    "Quantity must be greater than zero."
                )

            if quantity > available_stock:
                raise ValueError(
                    f"Insufficient stock. Only "
                    f"{available_stock} unit(s) available."
                )

            pending_deductions[prod_id] += quantity

            existing_cart_item = next(
                (c for c in cart if c["product_id"] == prod_id),
                None
            )

            if existing_cart_item:
                existing_cart_item["quantity"] += quantity

                existing_cart_item["line_total"] = (
                    existing_cart_item["quantity"] * product["price"]
                )

            else:
                cart.append({
                    "product_id": product["product_id"],
                    "product_name": product["product_name"],
                    "unit_price": product["price"],
                    "quantity": quantity,
                    "line_total": quantity * product["price"],
                })

            print(
                f"Added {quantity} x "
                f"{product['product_name']} to cart."
            )

        except ValueError as e:
            print(f"[Invalid Input] {e}")

    # Calculate subtotal and discount
    subtotal = sum(item["line_total"] for item in cart)

    discount_rate, discount_amount = calculate_discount(subtotal)

    final_total = subtotal - discount_amount

    # Deduct stock
    for item in inventory:
        deduction = pending_deductions[item["product_id"]]

        if deduction > 0:
            item["stock"] -= deduction

    # Create transaction record
    transaction_record = {
        "transaction_id": f"TXN-{len(transactions) + 1:04d}",
        "timestamp": datetime.datetime.now().strftime(
            "%Y-%m-%d %H:%M:%S"
        ),
        "items": cart,
        "subtotal": subtotal,
        "discount_rate": discount_rate,
        "discount_amount": discount_amount,
        "final_total": final_total,
    }

    transactions.append(transaction_record)

    save_inventory(inventory)
    save_transactions(transactions)

    print_receipt(transaction_record)


def restock_product(inventory):
    """Allows administrator to increase product stock."""
    display_products(inventory)

    try:
        prod_id = input(
            "\nEnter Product ID to restock: "
        ).strip().upper()

        product = next(
            (item for item in inventory
             if item["product_id"] == prod_id),
            None
        )

        if product is None:
            raise ValueError(
                f"Product ID '{prod_id}' was not found."
            )

        add_qty_input = input(
            f"Enter quantity to add to {product['product_name']} "
            f"(Current stock: {product['stock']}): "
        ).strip()

        if not add_qty_input.isdigit():
            raise ValueError(
                "Restock quantity must be a positive whole number."
            )

        add_qty = int(add_qty_input)

        if add_qty <= 0:
            raise ValueError(
                "Restock quantity must be greater than zero."
            )

        product["stock"] += add_qty

        save_inventory(inventory)

        print(
            f"Success! Updated {product['product_name']} "
            f"stock to {product['stock']}."
        )

    except ValueError as e:
        print(f"[Restock Error] {e}")


def generate_sales_summary(transactions):
    """Generates sales report."""
    print("\n" + "=" * 52)
    print("                   SALES SUMMARY")
    print("=" * 52)

    if not transactions:
        print("No sales transactions recorded yet.")
        print("=" * 52)
        return

    total_transactions = len(transactions)

    gross_sales = sum(
        t["subtotal"] for t in transactions
    )

    total_discounts = sum(
        t["discount_amount"] for t in transactions
    )

    net_revenue = sum(
        t["final_total"] for t in transactions
    )

    # Aggregate sales per product
    product_sales = {}

    for txn in transactions:
        for item in txn["items"]:
            pid = item["product_id"]

            if pid not in product_sales:
                product_sales[pid] = {
                    "name": item["product_name"],
                    "qty_sold": 0,
                    "gross_earned": 0.0,
                }

            product_sales[pid]["qty_sold"] += item["quantity"]

            product_sales[pid]["gross_earned"] += item["line_total"]

    print(f"Total Transactions : {total_transactions}")
    print(f"Gross Sales        : ₱{gross_sales:,.2f}")
    print(f"Total Discounts    : ₱{total_discounts:,.2f}")
    print(f"Net Revenue        : ₱{net_revenue:,.2f}")

    print("-" * 52)
    print("                 PRODUCT SALES")
    print("-" * 52)

    print(
        f"{'Product':<18} "
        f"{'Qty Sold':<12} "
        f"{'Gross Earned':<18}"
    )

    print("-" * 52)

    for pid, data in product_sales.items():
        print(
            f"{data['name']:<18} "
            f"{data['qty_sold']:<12} "
            f"₱{data['gross_earned']:,.2f}"
        )

    print("=" * 52)


def main():
    """Main menu of the inventory and sales system."""

    inventory = load_inventory()
    transactions = load_transactions()

    while True:
        print("\n" + "=" * 52)
        print("       COMPUTER ACCESSORIES STORE SYSTEM")
        print("=" * 52)

        print("[1] Display Products")
        print("[2] Process Customer Order")
        print("[3] Restock Product")
        print("[4] Generate Sales Summary")
        print("[5] Exit")

        print("=" * 52)

        choice = input("Enter your choice (1-5): ").strip()

        if choice == "1":
            display_products(inventory)

        elif choice == "2":
            process_order(inventory, transactions)

        elif choice == "3":
            restock_product(inventory)

        elif choice == "4":
            generate_sales_summary(transactions)

        elif choice == "5":
            print("\nThank you for using the system!")
            print("Goodbye!")
            break

        else:
            print("[Invalid Choice] Please enter a number from 1 to 5.")


# Run the program
if __name__ == "__main__":
    main()