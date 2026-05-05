from src.parser.cafef_parser import parse_article_html


def extract_features_from_html(html: str) -> dict:
    return parse_article_html(html)
