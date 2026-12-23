"""Public feed registry. Add a FeedSource to expand coverage."""

from dataclasses import dataclass


@dataclass(frozen=True)
class FeedSource:
    name: str
    url: str
    information_url: str
    region: str


SOURCES = (
    FeedSource("EIA Today in Energy", "https://www.eia.gov/rss/todayinenergy.xml", "https://www.eia.gov/tools/rssfeeds/", "US / global energy"),
    FeedSource("Federal Reserve", "https://www.federalreserve.gov/feeds/press_all.xml", "https://www.federalreserve.gov/feeds/feeds.htm", "US"),
    FeedSource("SEC Press Releases", "https://www.sec.gov/rss/news/press.xml", "https://www.sec.gov/files/about/secrss.shtml", "US"),
    FeedSource("FDA Press Releases", "https://www.fda.gov/about-fda/contact-fda/stay-informed/rss-feeds/press-releases/rss.xml", "https://www.fda.gov/about-fda/contact-fda/subscribe-podcasts-and-news-feeds", "US"),
    FeedSource("BLS Producer Prices", "https://www.bls.gov/feed/ppi.rss", "https://www.bls.gov/feed/", "US"),
    FeedSource("MIT Research News", "https://news.mit.edu/rss/research", "https://news.mit.edu/rss", "US / global research"),
    FeedSource("MIT Economics", "https://news.mit.edu/rss/topic/economics", "https://news.mit.edu/rss", "US / global research"),
    FeedSource("MIT Materials", "https://news.mit.edu/rss/topic/materials-science-and-engineering", "https://news.mit.edu/rss", "US / global research"),
    FeedSource("Utility Dive", "https://www.utilitydive.com/feeds/news/", "https://www.utilitydive.com/", "US utilities"),
    FeedSource("World Bank All About Finance", "https://blogs.worldbank.org/en/allaboutfinance/rss.xml", "https://blogs.worldbank.org/en/allaboutfinance", "Global"),
    FeedSource("ECB Press and Speeches", "https://www.ecb.europa.eu/rss/press.html", "https://www.ecb.europa.eu/home/html/rss.en.html", "Euro area"),
    FeedSource("MIT Real Estate", "https://news.mit.edu/rss/topic/real-estate", "https://news.mit.edu/rss", "US / global research"),
    FeedSource("MIT Business", "https://news.mit.edu/rss/topic/business", "https://news.mit.edu/rss", "US / global research"),
    FeedSource("Retail Dive", "https://www.retaildive.com/feeds/news/", "https://www.retaildive.com/", "US retail"),
    FeedSource("Marketing Dive", "https://www.marketingdive.com/feeds/news/", "https://www.marketingdive.com/", "US marketing"),
    FeedSource("J&J SEC Filings", "https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&CIK=0000200406&type=8-K&owner=exclude&count=40&output=atom", "https://www.sec.gov/search-filings", "US filings"),
    FeedSource("Walmart SEC Filings", "https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&CIK=0000104169&type=8-K&owner=exclude&count=40&output=atom", "https://www.sec.gov/search-filings", "US filings"),
)
