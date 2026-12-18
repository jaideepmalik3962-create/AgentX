"""
AgentX Calculator Tool

A restricted arithmetic evaluator that supports basic
mathematical operations without executing arbitrary Python code.
"""

import ast
import math
import operator


class CalculatorError(Exception):
    """Raised when a calculator expression is invalid."""


class SafeCalculator:
    """Evaluate supported arithmetic expressions safely."""

    OPERATORS = {
        ast.Add: operator.add,
        ast.Sub: operator.sub,
        ast.Mult: operator.mul,
        ast.Div: operator.truediv,
        ast.FloorDiv: operator.floordiv,
        ast.Mod: operator.mod,
        ast.Pow: operator.pow,
    }

    UNARY_OPERATORS = {
        ast.UAdd: operator.pos,
        ast.USub: operator.neg,
    }

    MAX_EXPRESSION_LENGTH = 200
    MAX_POWER = 100
    MAX_RESULT = 1e100

    def calculate(self, expression: str) -> float | int:
        """Calculate a mathematical expression."""

        if not isinstance(expression, str):
            raise CalculatorError("Expression must be text.")

        expression = expression.strip()

        if not expression:
            raise CalculatorError("Expression cannot be empty.")

        if len(expression) > self.MAX_EXPRESSION_LENGTH:
            raise CalculatorError("Expression is too long.")

        try:
            tree = ast.parse(expression, mode="eval")
            result = self._evaluate(tree.body)

            if isinstance(result, bool) or not isinstance(
                result, (int, float)
            ):
                raise CalculatorError("Invalid numerical result.")

            if not math.isfinite(result) or abs(result) > self.MAX_RESULT:
                raise CalculatorError("Result is outside the supported range.")

            return result

        except CalculatorError:
            raise

        except (SyntaxError, ValueError, TypeError, OverflowError):
            raise CalculatorError("Invalid mathematical expression.")

        except ZeroDivisionError:
            raise CalculatorError("Division by zero is not allowed.")

    def _evaluate(self, node):
        """Evaluate only explicitly supported AST nodes."""

        if isinstance(node, ast.Constant):
            if isinstance(node.value, bool) or not isinstance(
                node.value, (int, float)
            ):
                raise CalculatorError("Only numbers are supported.")

            if abs(node.value) > self.MAX_RESULT:
                raise CalculatorError("Number is too large.")

            return node.value

        if isinstance(node, ast.BinOp):
            operator_type = type(node.op)

            if operator_type not in self.OPERATORS:
                raise CalculatorError("Unsupported operator.")

            left = self._evaluate(node.left)
            right = self._evaluate(node.right)

            if operator_type is ast.Pow and abs(right) > self.MAX_POWER:
                raise CalculatorError("Exponent is too large.")

            result = self.OPERATORS[operator_type](left, right)

            if isinstance(result, float) and not math.isfinite(result):
                raise CalculatorError("Result is not finite.")

            if abs(result) > self.MAX_RESULT:
                raise CalculatorError("Result is too large.")

            return result

        if isinstance(node, ast.UnaryOp):
            operator_type = type(node.op)

            if operator_type not in self.UNARY_OPERATORS:
                raise CalculatorError("Unsupported unary operator.")

            return self.UNARY_OPERATORS[operator_type](
                self._evaluate(node.operand)
            )

        raise CalculatorError("Unsupported mathematical expression.")


calculator = SafeCalculator()


def calculate(expression: str) -> dict:
    """
    Public tool interface for AgentX.

    Returns a structured result suitable for agent integration.
    """

    try:
        result = calculator.calculate(expression)

        return {
            "success": True,
            "expression": expression,
            "result": result,
            "error": None,
        }

    except CalculatorError as error:
        return {
            "success": False,
            "expression": expression,
            "result": None,
            "error": str(error),
        }