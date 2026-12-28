"""
Module 4: Inventory Management
Compares current stock with the reorder threshold and finds low-stock items.
"""


class InventoryManager:
    def __init__(self, inventory_df):
        self.data = inventory_df

    def get_status(self, stock, threshold):
        if stock <= 0:
            return "Out of Stock"
        elif stock <= threshold:
            return "Low Stock"
        return "In Stock"

    def get_stock_report(self):
        """All items with a status column, low stock first."""
        df = self.data.copy()
        df["status"] = [self.get_status(s, t)
                        for s, t in zip(df["current_stock"], df["reorder_threshold"])]
        df = df.sort_values("current_stock")
        return df.to_dict(orient="records")

    def get_low_stock_items(self):
        """Items where current stock is at or below the threshold."""
        low = self.data[self.data["current_stock"] <= self.data["reorder_threshold"]]
        low = low.sort_values("current_stock")
        return low.to_dict(orient="records")

    def get_summary(self):
        report = self.get_stock_report()
        return {
            "total_items": len(report),
            "in_stock": sum(1 for r in report if r["status"] == "In Stock"),
            "low_stock": sum(1 for r in report if r["status"] == "Low Stock"),
            "out_of_stock": sum(1 for r in report if r["status"] == "Out of Stock"),
        }
