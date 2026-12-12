from abc import ABC, abstractmethod
from collections.abc import Iterable
from decimal import Decimal
from math import pi
from pathlib import Path
from tempfile import TemporaryDirectory


class IMovable(ABC):
    @abstractmethod
    def move(self, x: int, y: int) -> None: ...


class Point(IMovable):
    def __init__(self, x: int, y: int):
        self.x, self.y = x, y

    def move(self, x: int, y: int) -> None:
        self.x, self.y = x, y


class IDrawable(ABC):
    @abstractmethod
    def draw(self) -> None: ...


class IShape(ABC):
    @abstractmethod
    def get_area(self) -> float: ...

    @abstractmethod
    def get_perimeter(self) -> float: ...


class I3DShape(IShape):
    @abstractmethod
    def get_volume(self) -> float: ...


class Circle(IDrawable, IShape):
    def __init__(self, radius: float):
        self.radius = radius

    def draw(self) -> None:
        print(f"Круг, радиус {self.radius}")

    def get_area(self) -> float:
        return pi * self.radius**2

    def get_perimeter(self) -> float:
        return 2 * pi * self.radius


class Rectangle(IDrawable, IShape):
    def __init__(self, width: float, height: float):
        self.width, self.height = width, height

    def draw(self) -> None:
        print(f"Прямоугольник {self.width} × {self.height}")

    def get_area(self) -> float:
        return self.width * self.height

    def get_perimeter(self) -> float:
        return 2 * (self.width + self.height)


class Cube(I3DShape):
    def __init__(self, side: float):
        self.side = side

    def get_area(self) -> float:
        return 6 * self.side**2

    def get_perimeter(self) -> float:
        """Для куба вычисляем суммарную длину двенадцати рёбер."""
        return 12 * self.side

    def get_volume(self) -> float:
        return self.side**3


def draw_all(shapes: Iterable[IDrawable]) -> None:
    for shape in shapes:
        shape.draw()


def print_shape_info(shape: IShape) -> None:
    print(f"Площадь {shape.get_area():.2f}, периметр {shape.get_perimeter():.2f}")


class IDevice(ABC):
    @abstractmethod
    def print_document(self) -> None: ...

    @abstractmethod
    def scan(self) -> None: ...

    @abstractmethod
    def fax(self) -> None: ...


class LegacyPrinter(IDevice):
    def print_document(self) -> None:
        print("Принтер (IDevice): печать")

    def scan(self) -> None:
        pass

    def fax(self) -> None:
        pass


class LegacyScanner(IDevice):
    def print_document(self) -> None:
        pass

    def scan(self) -> None:
        print("Сканер (IDevice): сканирование")

    def fax(self) -> None:
        pass


class IPrinter(ABC):
    @abstractmethod
    def print_document(self) -> None: ...


class IScanner(ABC):
    @abstractmethod
    def scan(self) -> None: ...


class IFax(ABC):
    @abstractmethod
    def fax(self) -> None: ...


class Printer(IPrinter):
    def print_document(self) -> None:
        print("Принтер: печать")


class Scanner(IScanner):
    def scan(self) -> None:
        print("Сканер: сканирование")


class MultifunctionDevice(Printer, Scanner, IFax):
    def fax(self) -> None:
        print("МФУ: отправка факса")


class IPayable(ABC):
    @abstractmethod
    def pay(self, amount: Decimal) -> None: ...


class CreditCard(IPayable):
    def pay(self, amount: Decimal) -> None:
        print(f"Оплата картой: {amount:.2f} руб.")


class Cash(IPayable):
    def pay(self, amount: Decimal) -> None:
        print(f"Оплата наличными: {amount:.2f} руб.")


def process_payment(method: IPayable, amount: Decimal) -> None:
    method.pay(amount)


class ILogger(ABC):
    @abstractmethod
    def log(self, message: str) -> None: ...


class ConsoleLogger(ILogger):
    def log(self, message: str) -> None:
        print(message)


class FileLogger(ILogger):
    def __init__(self, path: Path):
        self.path = path

    def log(self, message: str) -> None:
        with self.path.open("a", encoding="utf-8") as file:
            file.write(message + "\n")


def do_work(logger: ILogger) -> None:
    logger.log("Работа завершена")


def main() -> None:
    print("Задание 1. Базовые интерфейсы")
    point = Point(0, 0)
    point.move(4, 7)
    print(f"Координаты точки: ({point.x}, {point.y})")
    circle, rectangle = Circle(3), Rectangle(4, 5)
    draw_all([circle, rectangle])

    print("\nЗадание 2. Наследование")
    cube = Cube(3)
    for shape in (circle, rectangle, cube):
        print_shape_info(shape)
    print(f"Объём куба: {cube.get_volume()}")

    print("\nЗадание 3. Разделение интерфейсов")
    LegacyPrinter().print_document()
    LegacyScanner().scan()
    Printer().print_document()
    Scanner().scan()
    device = MultifunctionDevice()
    device.print_document()
    device.scan()
    device.fax()

    print("\nЗадание 4. Полиморфизм")
    for method in (CreditCard(), Cash()):
        process_payment(method, Decimal("125.50"))
    do_work(ConsoleLogger())
    with TemporaryDirectory() as directory:
        log_path = Path(directory) / "work.log"
        do_work(FileLogger(log_path))
        print(f"Строка из work.log: {log_path.read_text(encoding='utf-8').strip()}")


if __name__ == "__main__":
    main()
