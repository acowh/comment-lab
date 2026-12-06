"""Synthetic replacement for the excluded course-derived live crawler."""


class CompanyNotFoundError(Exception):
    pass


class SyntheticCompany:
    def get_attribute(self, name):
        return "합성전자" if name == "data-content-value" else None


class SyntheticDriver:
    def find_elements(self, *_args):
        return [SyntheticCompany()]

    def quit(self):
        pass


def get_driver(headless=False):
    return SyntheticDriver()


def open_main(driver):
    pass


def search_company(driver, name):
    if name.strip() not in {"합성", "합성전자", "Synthetic"}:
        raise CompanyNotFoundError("검색 결과가 없습니다. 오프라인 예제에서는 '합성'을 입력하세요.")


def get_stock_code(driver):
    return "A999999"


def open_community(driver, stock_code):
    pass


def collect_comments(driver, limit=20):
    return ["합성 설문에 대한 긍정 의견", "합성 실적이 좋아 보입니다", "합성 향후 전망이 기대됩니다"][:limit]
