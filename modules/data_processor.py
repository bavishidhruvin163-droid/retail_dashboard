"""
Module 2: Data Processing
Reads the sales and inventory CSV files, cleans them and adds
calculated columns (revenue, cost, profit).
"""
import pandas as pd


class DataProcessor:
    # Columns that must be present in each CSV file
    SALES_COLUMNS = ["date", "order_id", "sku", "product_name", "category",
                     "store", "quantity", "unit_price", "unit_cost"]
    INVENTORY_COLUMNS = ["sku", "product_name", "category",
                         "current_stock", "reorder_threshold"]

    def __init__(self, sales_path, inventory_path):
        self.sales_path = sales_path
        self.inventory_path = inventory_path

    def check_columns(self, df, required_columns, file_name):
        """Raise an error if any required column is missing."""
        missing = [col for col in required_columns if col not in df.columns]
        if missing:
            raise ValueError(f"{file_name} is missing columns: {', '.join(missing)}")

    def load_sales(self):
        """Load and clean the sales CSV."""
        df = pd.read_csv(self.sales_path)
        df.columns = df.columns.str.strip().str.lower()
        self.check_columns(df, self.SALES_COLUMNS, "Sales CSV")

        # Remove empty rows and duplicate rows
        df = df.dropna(subset=["date", "sku", "quantity", "unit_price"])
        df = df.drop_duplicates()

        # Fix data types
        df["date"] = pd.to_datetime(df["date"], errors="coerce")
        df["quantity"] = pd.to_numeric(df["quantity"], errors="coerce")
        df["unit_price"] = pd.to_numeric(df["unit_price"], errors="coerce")
        df["unit_cost"] = pd.to_numeric(df["unit_cost"], errors="coerce").fillna(0)
        df = df.dropna(subset=["date", "quantity", "unit_price"])

        # Fill missing text values
        df["category"] = df["category"].fillna("Unknown")
        df["store"] = df["store"].fillna("Unknown")

        # Calculated columns
        df["revenue"] = df["quantity"] * df["unit_price"]
        df["cost"] = df["quantity"] * df["unit_cost"]
        df["profit"] = df["revenue"] - df["cost"]
        return df

    def load_inventory(self, default_threshold=10):
        """Load and clean the inventory CSV."""
        df = pd.read_csv(self.inventory_path)
        df.columns = df.columns.str.strip().str.lower()

        # reorder_threshold is optional: use the default from Settings if missing
        if "reorder_threshold" not in df.columns:
            df["reorder_threshold"] = default_threshold
        self.check_columns(df, self.INVENTORY_COLUMNS, "Inventory CSV")

        df = df.dropna(subset=["sku"])
        df = df.drop_duplicates(subset=["sku"])
        df["current_stock"] = pd.to_numeric(df["current_stock"], errors="coerce").fillna(0)
        df["reorder_threshold"] = pd.to_numeric(df["reorder_threshold"], errors="coerce")
        df["reorder_threshold"] = df["reorder_threshold"].fillna(default_threshold)
        return df
