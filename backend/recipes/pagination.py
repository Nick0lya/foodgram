from rest_framework.pagination import PageNumberPagination


class CustomPagination(PageNumberPagination):
    """
    Кастомный пагинатор. Поддерживает параметры:
    - page — номер страницы (по умолчанию 1)
    - limit — количество объектов на странице (по умолчанию 6)
    """
    page_size = 6
    page_size_query_param = 'limit'
    max_page_size = 100
