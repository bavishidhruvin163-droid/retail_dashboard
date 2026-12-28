"""
Module 3: Sales Analytics
Calculates KPIs, daily revenue, top SKUs and profit margins.
Also handles Module 5 (filters) through filter_data().
"""
import pandas as pd


class SalesAnalyzer:
    def __init__(self, sales_df):
        self.all_data = sales_df
        self.data = sales_df  # data after filters are applied

    def filter_data(self, start_date=None, end_date=None, category=None, store=None):
        """Filter sales by date range, category and store."""
        df = self.all_data
        if start_date:
            df = df[df["date"] >= pd.to_datetime(start_date)]
        if end_date:
            df = df[df["date"] <= pd.to_datetime(end_date)]
        if category and category != "All":
            df = df[df["category"] == category]
        if store and store != "All":
            df = df[df["store"] == store]
        self.data = df

    def get_categories(self):
        return sorted(self.all_data["category"].unique().tolist())

    def get_stores(self):
        return sorted(self.all_data["store"].unique().tolist())

    def get_date_range(self):
        """First and last date in the full data (for the filter boxes)."""
        return (self.all_data["date"].min().strftime("%Y-%m-%d"),
                self.all_data["date"].max().strftime("%Y-%m-%d"))

    def get_kpis(self):
        """Key numbers shown on the dashboard cards."""
        total_revenue = self.data["revenue"].sum()
        total_profit = self.data["profit"].sum()
        margin = (total_profit / total_revenue * 100) if total_revenue > 0 else 0
        return {
            "total_revenue": round(total_revenue, 2),
            "total_profit": round(total_profit, 2),
            "profit_margin": round(margin, 2),
            "total_orders": int(self.data["order_id"].nunique()),
            "units_sold": int(self.data["quantity"].sum()),
        }

    def get_daily_revenue(self):
        """Revenue and profit per day, for the line chart."""
        daily = self.data.groupby(self.data["date"].dt.date)[["revenue", "profit"]].sum()
        return {
            "labels": [str(d) for d in daily.index],
            "revenue": [round(v, 2) for v in daily["revenue"]],
            "profit": [round(v, 2) for v in daily["profit"]],
        }

    def get_top_skus(self, n=10):
        """Top n products by revenue."""
        top = (self.data.groupby(["sku", "product_name"])
               .agg(quantity=("quantity", "sum"),
                    revenue=("revenue", "sum"),
                    profit=("profit", "sum"))
               .reset_index()
               .sort_values("revenue", ascending=False)
               .head(n))
        top["margin"] = (top["profit"] / top["revenue"] * 100).round(2)
        top["revenue"] = top["revenue"].round(2)
        top["profit"] = top["profit"].round(2)
        return top.to_dict(orient="records")

    def get_category_summary(self):
        """Revenue, profit and margin % per category."""
        cat = self.data.groupby("category")[["revenue", "profit"]].sum()
        cat["margin"] = (cat["profit"] / cat["revenue"] * 100).round(2)
        return {
            "labels": cat.index.tolist(),
            "revenue": [round(v, 2) for v in cat["revenue"]],
            "margin": cat["margin"].tolist(),
        }
