import ddt
import unittest


@ddt.ddt
class TestNamedData(unittest.TestCase):
    class NonTrivialClass(object):
        pass

    @ddt.named_data(
        ['Single', 0, 1]
    )
    def test_single_named_value(self, value1, value2):
        self.assertGreater(value2, value1)

    @ddt.named_data(
        ['1st', 1, 2],
        ('2nd', 3, 4)
    )
    def test_multiple_named_value_seqs(self, value1, value2):
        self.assertGreater(value2, value1)

    @ddt.named_data(
        dict(name='1st', value2=1, value1=0),
        {'name': '2nd', 'value2': 1, 'value1': 0}
    )
    def test_multiple_named_value_dicts(self, value1, value2):
        self.assertGreater(value2, value1)

    @ddt.named_data(
        dict(name='1st', value2=1, value1=0),
        ('2nd', 0, 1)
    )
    def test_multiple_named_value_mixed(self, value1, value2):
        self.assertGreater(value2, value1)

    @ddt.named_data(
        ['Passes', NonTrivialClass(), True],
        ('Fails', 1, False)
    )
    def test_seq_with_nontrivial_type(self, value, passes):
        if passes:
            self.assertIsInstance(value, self.NonTrivialClass)
        else:
            self.assertNotIsInstance(value, self.NonTrivialClass)

    @ddt.named_data(
        {'name': 'Passes', 'value': NonTrivialClass(), 'passes': True},
        {'name': 'Fails', 'value': 1, 'passes': False}
    )
    def test_dict_with_nontrivial_type(self, value, passes):
        if passes:
            self.assertIsInstance(value, self.NonTrivialClass)
        else:
            self.assertNotIsInstance(value, self.NonTrivialClass)

    def test_missing_name_dict(self):
        with self.assertRaises(KeyError):
            @ddt.named_data(
                {'not_a_name': 'oops', 'value': 1}
            )
            def _internal_test(value):
                pass

    def test_name_uses_dunder_name_attribute(self):
        def my_func():
            pass

        class MyClass(object):
            pass

        class CustomNamed(object):
            def __init__(self, label):
                self.__name__ = label

        @ddt.ddt
        class Sample(object):
            @ddt.named_data(
                [my_func, 1],
                (MyClass, 2),
                [CustomNamed('custom_case'), 3],
                {'name': my_func, 'value': 4},
                {'name': MyClass, 'value': 5},
                ['plain', 6],
                [7, 7],
            )
            def test_case(self, value):
                return value

        generated = sorted(k for k in Sample.__dict__ if k.startswith('test_case_'))
        self.assertEqual(
            generated,
            [
                'test_case_1_my_func',
                'test_case_2_MyClass',
                'test_case_3_custom_case',
                'test_case_4_my_func',
                'test_case_5_MyClass',
                'test_case_6_plain',
                'test_case_7_7',
            ],
        )

        instance = Sample()
        self.assertEqual([getattr(instance, name)() for name in generated], [1, 2, 3, 4, 5, 6, 7])

    def test_name_falls_back_to_str_for_invalid_dunder_name(self):
        class NonStringName(object):
            __name__ = 42

            def __str__(self):
                return 'fallback_non_str'

        class EmptyStringName(object):
            __name__ = ''

            def __str__(self):
                return 'fallback_empty'

        @ddt.ddt
        class Sample(object):
            @ddt.named_data(
                [NonStringName(), 1],
                {'name': EmptyStringName(), 'value': 2},
            )
            def test_case(self, value):
                return value

        generated = sorted(k for k in Sample.__dict__ if k.startswith('test_case_'))
        self.assertEqual(
            generated,
            [
                'test_case_1_fallback_non_str',
                'test_case_2_fallback_empty',
            ],
        )

        instance = Sample()
        self.assertEqual([getattr(instance, name)() for name in generated], [1, 2])
