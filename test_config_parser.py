import unittest
from main import ConfigParser


class TestConfigParser(unittest.TestCase):
    def test_simple_config(self):
        parser = ConfigParser()
        config = """
        MAX <- 10
        OFFSET <- 5

        {
            VALUE1 : $(MAX),
            VALUE2 : $(+ MAX OFFSET),
            VALUE3 : $(* MAX 2)
        }
        """
        result = parser.parse(config)
        self.assertEqual(result["VALUE1"], 10)
        self.assertEqual(result["VALUE2"], 15)
        self.assertEqual(result["VALUE3"], 20)

    def test_with_strings(self):
        parser = ConfigParser()
        config = """
        {
            NAME : @"Test Shop",
            PORT : 8080
        }
        """
        result = parser.parse(config)
        self.assertEqual(result["NAME"], "Test Shop")
        self.assertEqual(result["PORT"], 8080)


if __name__ == "__main__":
    unittest.main()