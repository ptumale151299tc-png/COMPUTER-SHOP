
import csv
import json
import os
from datetime import datetime

CSV_FILE = "products.csv"
INV_FILE = "inventory.json"
TXN_FILE = "transactions.json"

DEFAULT_PRODUCTS = [
    ["product_id", "product_name", "price", "stock"],
    ["P001", "Keyboard", 750, 15],
    ["P002", "Mouse", 450, 20],
    ["P003", "Monitor", 5500, 8],
    ["P004", "Headset", 1200, 10],
    ["P005", "Webcam", 1500, 5],
    ["P006", "USB Cable", 150, 30]
]


def load_json(file, default):
    if os.path.exists(file):
        with open(file, encoding="utf-8") as f:
            return json.load(f)
    return default


def save_json(file, data):
    with open(file, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4)


def init_inventory():
    inv = load_json(INV_FILE, None)
    if inv is not None:
        return inv

    if not os.path.exists(CSV_FILE):
        with open(CSV_FILE, "w", newline="", encoding="utf-8") as f:
            csv.writer(f).writerows(DEFAULT_PRODUCTS)

    with open(CSV_FILE, encoding="utf-8") as f:
        inv = [
            {"product_id": r["product_id"].strip(),
             "product_name": r["product_name"].strip(),
             "price": float(r["price"]),
             "stock": int(r["stock"])}
            for r in csv.DictReader(f)
        ]

    save_json(INV_FILE, inv)
    return inv


def display_products(inv):
    print("\n" + "=" * 55)
    print(f"{'ID':<8}{'Product':<18}{'Price (₱)':<15}{'Stock'}")
    print("-" * 55)

    for p in inv:
        print(f"{p['product_id']:<8}{p['product_name']:<18}"
              f"₱{p['price']:<14,.2f}{p['stock']}")

    print("=" * 55)


def print_receipt(txn):
    print("\n" + "*" * 55)
    print("       COMPUTER ACCESSORIES STORE")
    print("              OFFICIAL RECEIPT")
    print("*" * 55)
    print("Transaction ID:", txn["transaction_id"])
    print("Date:", txn["timestamp"])
    print("-" * 55)

    for i in txn["items"]:
        print(f"{i['product_name']:<18} {i['quantity']} x "
              f"₱{i['unit_price']:,.2f} = ₱{i['line_total']:,.2f}")

    print("-" * 55)
    print(f"Subtotal:          ₱{txn['subtotal']:,.2f}")
    print(f"Discount:         -₱{txn['discount_amount']:,.2f}")
    print(f"FINAL TOTAL:       ₱{txn['final_total']:,.2f}")
    print("*" * 55)


def process_order(inv, txns):
    cart = []
    pending = {}

    while True:
        display_products(inv)
        pid = input("\nProduct ID (DONE/CANCEL): ").strip().upper()

        if pid == "CANCEL":
            print("Order cancelled.")
            return

        if pid == "DONE":
            if cart:
                break
            print("Cart is empty.")
            continue

        prod = next((p for p in inv if p["product_id"] == pid), None)

        if not prod:
            print("Invalid Product ID.")
            continue

        available = prod["stock"] - pending.get(pid, 0)

        if available <= 0:
            print("Product is out of stock.")
            continue

        try:
            qty = int(input(f"Quantity (Available: {available}): "))
            if not 0 < qty <= available:
                print("Invalid quantity.")
                continue
        except ValueError:
            print("Please enter a valid number.")
            continue

        pending[pid] = pending.get(pid, 0) + qty

        item = next((i for i in cart if i["product_id"] == pid), None)

        if item:
            item["quantity"] += qty
            item["line_total"] = item["quantity"] * prod["price"]
        else:
            cart.append({
                "product_id": pid,
                "product_name": prod["product_name"],
                "unit_price": prod["price"],
                "quantity": qty,
                "line_total": qty * prod["price"]
            })

        print("Product added to cart!")

    subtotal = sum(i["line_total"] for i in cart)

    rate = (0.15 if subtotal >= 10000 else
            0.10 if subtotal >= 5000 else
            0.05 if subtotal >= 2000 else 0)

    discount = subtotal * rate

    for p in inv:
        p["stock"] -= pending.get(p["product_id"], 0)

    txn = {
        "transaction_id": f"TXN-{len(txns) + 1:04d}",
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "items": cart,
        "subtotal": subtotal,
        "discount_rate": rate,
        "discount_amount": discount,
        "final_total": subtotal - discount
    }

    txns.append(txn)
    save_json(INV_FILE, inv)
    save_json(TXN_FILE, txns)
    print_receipt(txn)


def restock_product(inv):
    display_products(inv)

    pid = input("\nProduct ID to restock: ").strip().upper()
    prod = next((p for p in inv if p["product_id"] == pid), None)

    if not prod:
        print("Product not found.")
        return

    try:
        qty = int(input("Quantity to add: "))
        if qty <= 0:
            print("Quantity must be greater than zero.")
            return

        prod["stock"] += qty
        save_json(INV_FILE, inv)
        print(f"Stock updated! New stock: {prod['stock']}")

    except ValueError:
        print("Invalid quantity.")


def sales_summary(txns):
    print("\n========== SALES SUMMARY ==========")

    if not txns:
        print("No sales recorded.")
        return

    print("Transactions:", len(txns))
    print(f"Gross Sales: ₱{sum(t['subtotal'] for t in txns):,.2f}")
    print(f"Discounts:   ₱{sum(t['discount_amount'] for t in txns):,.2f}")
    print(f"Net Revenue: ₱{sum(t['final_total'] for t in txns):,.2f}")

    sales = {}

    for t in txns:
        for i in t["items"]:
            p = sales.setdefault(i["product_id"], {
                "name": i["product_name"], "qty": 0, "total": 0
            })
            p["qty"] += i["quantity"]
            p["total"] += i["line_total"]

    print("\nPRODUCT SALES")
    print("-" * 45)

    for p in sales.values():
        print(f"{p['name']:<18} {p['qty']:<8} ₱{p['total']:,.2f}")


def main():
    inv = init_inventory()
    txns = load_json(TXN_FILE, [])

    actions = {
        "1": lambda: display_products(inv),
        "2": lambda: process_order(inv, txns),
        "3": lambda: restock_product(inv),
        "4": lambda: sales_summary(txns)
    }

    while True:
        print("""
========================================
    COMPUTER ACCESSORIES STORE SYSTEM
========================================
[1] Display Products
[2] Process Customer Order
[3] Restock Product
[4] Generate Sales Summary
[5] Exit
========================================""")

        choice = input("Enter choice (1-5): ").strip()

        if choice == "5":
            print("Thank you for using the system!")
            break

        actions.get(choice, lambda: print("Invalid choice!"))()


if __name__ == "__main__":
    main()
