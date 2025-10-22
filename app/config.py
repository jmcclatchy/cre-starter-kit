
WATCHLIST_TICKERS = ["PLD","O","SPG","AVB","EQR","MAA","VICI","GLPI","HST","PK","RHP",
                     "MAR","HLT","H","IHG","WH","CHH",
                     "AMT","CCI","SBAC","EQIX","DLR","IRM",
                     "FR","REXR","TRNO","EGP",
                     "KIM","REG","FRT","MAC",
                     "ESS","UDR","CPT","INVH","AMH","ELS","SUI",
                     "PSA","EXR","CUBE","NSA",
                     "VTR","WELL","PEAK","MPW","OHI",
                     "BXP","VNO","SLG","KRC","DEI","CUZ","SAFE"]

# Free headline feeds (headlines only; click-through may be paywalled)
RSS_SOURCES = [
  {"name":"Reuters Real Estate","url":"https://feeds.reuters.com/reuters/USRealEstate"},
  {"name":"CNBC Real Estate","url":"https://www.cnbc.com/id/10000115/device/rss/rss.html"},
  {"name":"Yahoo Finance Real Estate","url":"https://finance.yahoo.com/topic/real-estate/rss/"},
  {"name":"Financial Times Property","url":"https://www.ft.com/property?format=rss"}
]

# Minimal IR homepages to find events/.ics (expand as needed)
IR_HOME = {
    "PLD": "https://ir.prologis.com",
    "O": "https://investors.realtyincome.com",
    "SPG": "https://investors.simon.com",
    "AVB": "https://investors.avalonbay.com",
    "EQR": "https://investor.equityapartments.com",
    "MAA": "https://ir.maac.com",
    "VICI": "https://investors.viciproperties.com",
    "GLPI": "https://investors.glpropinc.com",
    "HST": "https://www.hosthotels.com/investors",
    "PK": "https://ir.pkhotelsandresorts.com",
    "RHP": "https://ir.rymanhp.com",
    "MAR": "https://marriott.gcs-web.com",
    "HLT": "https://ir.hilton.com",
    "H": "https://investors.hyatt.com",
    "IHG": "https://www.ihgplc.com/en/investors",
    "WH": "https://investor.wyndhamhotels.com",
    "CHH": "https://investor.choicehotels.com"
}

SEC_HEADERS = {
    "User-Agent": "CRE-Intel-Starter/0.2 (contact@example.com)",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8"
}
