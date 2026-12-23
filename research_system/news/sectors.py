"""Sector concepts. Alternatives within one concept count only once."""

SECTORS = {
    "Information Technology": (
        "semiconductor|semiconductors|chipmaker|chipmakers|chip manufacturing", "software|software spending",
        "cloud computing|cloud services", "data center|data centers|data centre|data centres",
        "artificial intelligence infrastructure|AI infrastructure|AI chips|AI chip", "computing hardware|computer chips",
    ),
    "Healthcare": (
        "healthcare|health care", "hospital|hospitals", "clinical trial|clinical trials",
        "drug approval|drug approvals|FDA approval|FDA authorizes|FDA grants|FDA approves|FDA proposes|FDA granted|FDA approved",
        "medical device|medical devices", "pharmaceutical|pharmaceuticals|biopharma|biotech",
        "vaccine|vaccines|vaccination", "medical treatment|medical treatments|drug development",
    ),
    "Financials": (
        "bank|banks|banking|bankers", "insurance|insurers|reinsurance", "capital markets|financial markets|IPO|IPOs|initial public offerings|follow-on offerings",
        "lending|loan growth|loans", "interest rates|interest rate", "monetary policy|policy rate|policy rates",
        "asset management|investment management", "banking regulations|bank capital|capital buffers",
    ),
    "Industrials": (
        "manufacturing|manufacturers|manufacturer", "industrial production|industrial output",
        "railway|railways|rail freight", "aviation|aircraft|airlines", "factory|factories",
        "freight|logistics", "industrial equipment|industrial machinery", "construction equipment|engineering services",
    ),
    "Energy": (
        "crude oil|petroleum|oil prices|oil production", "natural gas|LNG", "refinery|refineries|refining",
        "renewable energy|renewables", "offshore wind|wind power|wind farms", "nuclear power|nuclear capacity|nuclear generation",
        "oil and gas|oil markets|fuel market|fuel markets", "solar power|solar generation|solar energy",
    ),
    "Utilities": (
        "electricity|electric power|power generation", "power grid|electric grid|electrical grid",
        "electric utility|electric utilities|utilities|utility company", "power plant|power plants|nuclear power plant",
        "transmission lines|transmission line|grid expansion|power demand|electricity grid", "hydropower|hydroelectric",
    ),
    "Materials": (
        "mining|mineral extraction|minerals", "copper|steel|aluminum|aluminium", "chemicals|chemical industry",
        "lithium|nickel|rare earths", "commodity prices|industrial metals", "cement production|cement prices", "building materials|construction materials",
    ),
    "Consumer Staples": (
        "grocery|groceries|supermarket|supermarkets", "packaged food|food prices|food producers",
        "household products|household cleaning products|household cleaning brand", "beverages|beverage industry",
        "consumer staples|staples manufacturers", "food retail|grocery retail",
    ),
    "Consumer Discretionary": (
        "retail sales|retailers|retailer|retail industry", "shoppers|shopping malls|mall shoppers",
        "automaker|automakers|automobile|automobiles", "consumer spending|consumer demand",
        "tourism|hotels|restaurants", "luxury goods|apparel|footwear", "automotive|vehicle sales|car sales",
    ),
    "Real Estate": (
        "real estate|real property", "property market|property markets|commercial property",
        "housing market|housing purchases|home purchases|home sales", "rental housing|housing rents|office rents",
        "REIT|REITs", "property development|commercial real estate",
    ),
    "Communication Services": (
        "telecom|telecommunications|telecommunication", "broadcasting|broadcasters", "streaming media|streaming services",
        "advertising|advertisers|ad sales|ads", "video games|gaming industry", "television industry|record labels",
        "social media platforms|social media advertising",
    ),
}
