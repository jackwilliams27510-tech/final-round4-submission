from datamodel import Portfolio, Order, State, Listing
import numpy as np

# BACK TO BASICS: Strategy 7 (11,834) with threshold lowered to 1.23
class Trader:
    def __init__(self):
        self.pos_limit = 60
        self.pair = ("HATFIELD_STOCKS", "COLLINGWOOD_STOCKS")
        self.model = {"alpha": 3.97, "beta": 1.01, "threshold": 1.23}  # Was 1.25
        self.res_buffer = []
       
    def run(self, state: State):
        orders = []
       
        for product in state.products:
            try:
                listings = Listing(state.orderbook[product], product)
                buys = listings.buy_orders
                sells = listings.sell_orders
               
                if not buys or not sells:
                    continue
                   
                highest_bid = list(buys.keys())[0]
                bid_vol = abs(buys[highest_bid])
                lowest_ask = list(sells.keys())[0]
                ask_vol = abs(sells[lowest_ask])
                mid = (highest_bid + lowest_ask) / 2
                spread = lowest_ask - highest_bid
                current_q = state.positions.get(product, 0)
               
                # CASTLE: Ultra-aggressive (from Strategy 7)
                if product == "CASTLE_STOCKS" and spread >= 4:
                    if spread >= 10:
                        mm = int(min(bid_vol, ask_vol, 40))
                    elif spread >= 9:
                        mm = int(min(bid_vol, ask_vol, 35))
                    elif spread >= 8:
                        mm = int(min(bid_vol, ask_vol, 30))
                    elif spread >= 7:
                        mm = int(min(bid_vol, ask_vol, 26))
                    elif spread >= 6:
                        mm = int(min(bid_vol, ask_vol, 22))
                    elif spread >= 5:
                        mm = int(min(bid_vol, ask_vol, 18))
                    else:
                        mm = int(min(bid_vol, ask_vol, 14))
                   
                    if mm > 0:
                        if abs(current_q + mm) <= self.pos_limit:
                            orders.append(Order(product, highest_bid + 1, mm))
                        if abs(current_q - mm) <= self.pos_limit:
                            orders.append(Order(product, lowest_ask - 1, -mm))
               
                # PAIR: Basic approach
                if product == self.pair[0]:
                    A = product
                    B = self.pair[1]
                    bookB = state.orderbook.get(B)
                   
                    if not bookB:
                        continue
                       
                    listingsB = Listing(bookB, B)
                    if not listingsB.buy_orders or not listingsB.sell_orders:
                        continue
                       
                    bidB = list(listingsB.buy_orders.keys())[0]
                    askB = list(listingsB.sell_orders.keys())[0]
                    midB = (bidB + askB) / 2
                   
                    fair_A = self.model["alpha"] + self.model["beta"] * midB
                    res = mid - fair_A
                   
                    self.res_buffer.append(res)
                    if len(self.res_buffer) > 200:
                        self.res_buffer.pop(0)
                   
                    if len(self.res_buffer) > 10:
                        mean_res = np.mean(self.res_buffer)
                        std_res = np.std(self.res_buffer)
                       
                        if std_res > 0.01:
                            z = (res - mean_res) / std_res
                           
                            if abs(z) > self.model["threshold"]:
                                q_hat = int(np.clip(-24 * z, -self.pos_limit, self.pos_limit))
                                q_col = int(np.round(q_hat * self.model["beta"]))
                               
                                pos_A = current_q
                                pos_B = state.positions.get(B, 0)
                               
                                if q_hat > 0:
                                    qty_A = min(q_hat, self.pos_limit - pos_A)
                                    if qty_A > 0:
                                        orders.append(Order(A, lowest_ask, qty_A))
                                elif q_hat < 0:
                                    qty_A = max(q_hat, -self.pos_limit - pos_A)
                                    if qty_A < 0:
                                        orders.append(Order(A, highest_bid, qty_A))
                               
                                if -q_col > 0:
                                    qty_B = min(-q_col, self.pos_limit - pos_B)
                                    if qty_B > 0:
                                        orders.append(Order(B, askB, qty_B))
                                elif -q_col < 0:
                                    qty_B = max(-q_col, -self.pos_limit - pos_B)
                                    if qty_B < 0:
                                        orders.append(Order(B, bidB, qty_B))
                       
            except Exception:
                continue
               
        return orders






