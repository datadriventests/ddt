import os
import json
import sys
import unittest
from sys import modules
import pytest

try:
    from unittest import mock
except ImportError:
    import mock

from ddt import ddt, data, file_data, idata, named_data, unpack, TestNameFormat

from test.mycode import has_three_elements


class CustomClass:
    pass


@pytest.mark.parametrize('extension', ['json', 'yaml'])
@pytest.mark.parametrize('named', [False, True])
@pytest.mark.parametrize('unpacked', [False, True])
def test_file_data_unpack_sequences(tmp_path, extension, named, unpacked):
    """File data unpacks positional values only when requested."""
    rows = [['some', 'data'], ['another', 'point']]
    payload = {'first': rows[0], 'second': rows[1]} if named else rows
    path = tmp_path / ('values.' + extension)
    if extension == 'yaml':
        import yaml
        path.write_text(yaml.safe_dump(payload), encoding='utf-8')
    else:
        path.write_text(json.dumps(payload), encoding='utf-8')

    class FileData:
        def test_values(self, *values):
            return values

    if unpacked:
        FileData.test_values = unpack(FileData.test_values)
    FileData.test_values = file_data(str(path))(FileData.test_values)
    FileData = ddt(FileData)

    instance = FileData()
    values = [getattr(instance, name)() for name in sorted(FileData.__dict__)
              if name.startswith('test_values_')]
    expected = [tuple(row) if unpacked else (row,) for row in rows]
    assert values == expected


@ddt
class Dummy(object):
    """
    Dummy class to test the data decorator on
    """

    @data(1, 2, 3, 4)
    def test_something(self, value):
        return value


@ddt(testNameFormat=TestNameFormat.DEFAULT)
class DummyTestNameFormatDefault(object):
    """
    Dummy class to test the ddt decorator that generates test names using the
    default format (index and values).
    """

    @data("a", "b", "c", "d")
    def test_something(self, value):
        return value


@ddt(testNameFormat=TestNameFormat.INDEX_ONLY)
class DummyTestNameFormatIndexOnly(object):
    """
    Dummy class to test the ddt decorator that generates test names using only
    the index.
    """

    @data("a", "b", "c", "d")
    def test_something(self, value):
        return value


@ddt
class DummyInvalidIdentifier():
    """
    Dummy class to test the data decorator receiving values invalid characters
    identifiers
    """

    @data('32v2 g #Gmw845h$W b53wi.')
    def test_data_with_invalid_identifier(self, value):
        return value


@ddt
class FileDataDummy(object):
    """
    Dummy class to test the file_data decorator on
    """

    @file_data("data/test_data_dict.json")
    def test_something_again(self, value):
        return value


@ddt
class JSONFileDataMissingDummy(object):
    """
    Dummy class to test the file_data decorator on when
    JSON file is missing
    """

    @file_data("data/test_data_dict_missing.json")
    def test_something_again(self, value):
        return value


@ddt
class YAMLFileDataMissingDummy(object):
    """
    Dummy class to test the file_data decorator on when
    YAML file is missing
    """

    @file_data("data/test_data_dict_missing.yaml")
    def test_something_again(self, value):
        return value


def test_data_decorator():
    """
    Test the ``data`` method decorator
    """

    def hello():
        pass

    pre_size = len(hello.__dict__)
    keys = set(hello.__dict__.keys())
    data_hello = data(1, 2)(hello)
    dh_keys = set(data_hello.__dict__.keys())
    post_size = len(data_hello.__dict__)

    assert post_size == pre_size + 2
    extra_attrs = list(dh_keys - keys)
    extra_attrs.sort()
    assert len(extra_attrs) == 2
    assert getattr(data_hello, extra_attrs[0]) == 1
    assert getattr(data_hello, extra_attrs[1]) == (1, 2)


def test_file_data_decorator_with_dict():
    """
    Test the ``file_data`` method decorator
    """

    def hello():
        pass

    pre_size = len(hello.__dict__)
    keys = set(hello.__dict__.keys())
    data_hello = data("test_data_dict.json")(hello)

    dh_keys = set(data_hello.__dict__.keys())
    post_size = len(data_hello.__dict__)
    assert post_size == pre_size + 2

    extra_attrs = list(dh_keys - keys)
    extra_attrs.sort()
    assert len(extra_attrs) == 2
    assert getattr(data_hello, extra_attrs[0]) == 1
    assert getattr(data_hello, extra_attrs[1]) == ("test_data_dict.json",)


def _is_test(x):
    return x.startswith('test_')


def test_ddt():
    """
    Test the ``ddt`` class decorator
    """
    tests = len(list(filter(_is_test, Dummy.__dict__)))
    assert tests == 4


def test_ddt_format_test_name_index_only():
    """
    Test the ``ddt`` class decorator with ``INDEX_ONLY`` test name format
    """
    tests = set(filter(_is_test, DummyTestNameFormatIndexOnly.__dict__))
    assert len(tests) == 4

    indexes = range(1, 5)
    dataSets = ["a", "b", "c", "d"]  # @data from DummyTestNameFormatIndexOnly
    for i, d in zip(indexes, dataSets):
        assert ("test_something_{}".format(i) in tests)
        assert not ("test_something_{}_{}".format(i, d) in tests)


def test_ddt_format_test_name_default():
    """
    Test the ``ddt`` class decorator with ``DEFAULT`` test name format
    """
    tests = set(filter(_is_test, DummyTestNameFormatDefault.__dict__))
    assert len(tests) == 4

    indexes = range(1, 5)
    dataSets = ["a", "b", "c", "d"]  # @data from DummyTestNameFormatDefault
    for i, d in zip(indexes, dataSets):
        assert not ("test_something_{}".format(i) in tests)
        assert ("test_something_{}_{}".format(i, d) in tests)


def test_value_only_keeps_existing_test_names():
    def collect(*values):
        @ddt(testNameFormat=TestNameFormat.VALUE_ONLY)
        class Cases(unittest.TestCase):
            @data(*values)
            def test_recording(self, value):
                return value

        return {name: getattr(Cases(), name)()
                for name in unittest.TestLoader().getTestCaseNames(Cases)}

    original = collect('red', 'dark blue')
    assert original == {'test_recording_red': 'red', 'test_recording_dark_blue': 'dark blue'}
    assert collect('green', 'red', 'dark blue') == dict(original, test_recording_green='green')


def test_value_only_named_data():
    @ddt(testNameFormat=TestNameFormat.VALUE_ONLY)
    class Cases:
        @named_data(('first case', {'a': 1}))
        def test_dict(self, value):
            return value

    assert Cases().test_dict_first_case() == {'a': 1}


@pytest.mark.parametrize('values', [('a', 'a'), ('a b', 'a-b'), ('existing',)])
def test_value_only_rejects_name_collisions(values):
    class Cases:
        @idata(iter(values), index_len=3)
        def test_case(self, value):
            pass

        def test_case_existing(self):
            pass

    with pytest.raises(ValueError, match='test_case_'):
        ddt(testNameFormat=TestNameFormat.VALUE_ONLY)(Cases)


def test_value_only_rejects_collisions_with_file_data(tmp_path):
    path = tmp_path / 'values.json'
    path.write_text('["red"]', encoding='utf-8')

    class Cases:
        @data('red')
        def test_case_1(self, value):
            pass

        @file_data(str(path))
        def test_case(self, value):
            pass

    with pytest.raises(ValueError, match='test_case_1_red'):
        ddt(testNameFormat=TestNameFormat.VALUE_ONLY)(Cases)


def test_value_only_requires_a_stable_name():
    class Cases:
        @data(object())
        def test_case(self, value):
            pass

    with pytest.raises(ValueError, match='named_data'):
        ddt(testNameFormat=TestNameFormat.VALUE_ONLY)(Cases)


def test_idata_single_argument():
    """Test that the single-argument form of ``idata`` works."""
    payload = [5, 12, 13]

    @ddt
    class Dummy(object):
        """Dummy class to test that the ``idata(iterable)`` decorator works."""
        @idata(payload)
        def test_something(self, value):
            return value

    tests = list(filter(_is_test, Dummy.__dict__))
    assert len(tests) == len(payload)

    expected_tests = [
        "test_something_{:1d}_{}".format(i + 1, v) for i, v in enumerate(payload)
    ]
    assert sorted(tests) == sorted(expected_tests)


def test_idata_automatic_zero_padding():
    """
    Test that the single-argument form of ``idata`` zero-pads its keys so the
    lengths all match
    """
    payload = range(15)

    @ddt
    class Dummy(object):
        """Dummy class to test that the ``idata(iterable)`` decorator works."""
        @idata(payload)
        def test_something(self, value):
            return value

    tests = list(filter(_is_test, Dummy.__dict__))
    assert len(tests) == len(payload)

    expected_tests = [
        "test_something_{:02d}_{}".format(i + 1, v) for i, v in enumerate(payload)
    ]
    assert sorted(tests) == sorted(expected_tests)


def test_idata_override_index_len():
    """
    Test that overriding ``index_len`` in ``idata`` can allow additional
    zero-padding to be added.
    """
    payload = [4, 2, 1]

    @ddt
    class Dummy(object):
        @idata(payload, index_len=2)
        def test_something(self, value):
            return value

    tests = list(filter(_is_test, Dummy.__dict__))
    assert len(tests) == len(payload)

    expected_tests = [
        "test_something_{:02d}_{}".format(i + 1, v) for i, v in enumerate(payload)
    ]
    assert sorted(tests) == sorted(expected_tests)


def test_idata_consumable_iterator():
    """
    Test that using ``idata`` with a consumable iterator still generates the
    expected tests.
    """
    payload = [51, 78, 2]

    def consumable_iterator():
        # Not using `yield from` for Python 2.7.
        for i in payload:
            yield i

    @ddt
    class Dummy(object):
        @idata(consumable_iterator())
        def test_something(self, value):
            return value

    tests = list(filter(_is_test, Dummy.__dict__))

    expected_tests = [
        "test_something_{:1d}_{}".format(i + 1, v) for i, v in enumerate(payload)
    ]
    assert sorted(tests) == sorted(expected_tests)


def test_file_data_test_creation():
    """
    Test that the ``file_data`` decorator creates two tests
    """

    tests = len(list(filter(_is_test, FileDataDummy.__dict__)))
    assert tests == 2


def test_file_data_test_names_dict():
    """
    Test that ``file_data`` creates tests with the correct name

    Name is the the function name plus the key in the JSON data,
    when it is parsed as a dictionary.
    """

    tests = set(filter(_is_test, FileDataDummy.__dict__))

    tests_dir = os.path.dirname(__file__)
    test_data_path = os.path.join(tests_dir, 'data/test_data_dict.json')
    test_data = json.loads(open(test_data_path).read())
    index_len = len(str(len(test_data)))
    created_tests = set([
        "test_something_again_{0:0{2}}_{1}".format(index + 1, name, index_len)
        for index, name in enumerate(test_data.keys())
    ])

    assert tests == created_tests


def test_feed_data_data():
    """
    Test that data is fed to the decorated tests
    """
    tests = filter(_is_test, Dummy.__dict__)

    values = []
    obj = Dummy()
    for test in tests:
        method = getattr(obj, test)
        values.append(method())

    assert set(values) == set([1, 2, 3, 4])


def test_feed_data_file_data():
    """
    Test that data is fed to the decorated tests from a file
    """
    tests = filter(_is_test, FileDataDummy.__dict__)

    values = []
    obj = FileDataDummy()
    for test in tests:
        method = getattr(obj, test)
        values.extend(method())

    assert set(values) == set([10, 12, 15, 15, 12, 50])


def test_feed_data_file_data_missing_json():
    """
    Test that a ValueError is raised when JSON file is missing
    """
    tests = filter(_is_test, JSONFileDataMissingDummy.__dict__)

    obj = JSONFileDataMissingDummy()
    for test in tests:
        method = getattr(obj, test)
        with pytest.raises(ValueError):
            method()


def test_feed_data_file_data_missing_yaml():
    """
    Test that a ValueError is raised when YAML file is missing
    """
    tests = filter(_is_test, YAMLFileDataMissingDummy.__dict__)

    obj = YAMLFileDataMissingDummy()
    for test in tests:
        method = getattr(obj, test)
        with pytest.raises(ValueError):
            method()


def test_ddt_data_name_attribute():
    """
    Test the ``__name__`` attribute handling of ``data`` items with ``ddt``
    """

    def hello():
        pass

    class Myint(int):
        pass

    class Mytest(object):
        pass

    d1 = Myint(1)
    d1.__name__ = 'data1'

    d2 = Myint(2)

    data_hello = data(d1, d2)(hello)
    setattr(Mytest, 'test_hello', data_hello)

    ddt_mytest = ddt(Mytest)
    assert getattr(ddt_mytest, 'test_hello_1_data1')
    assert getattr(ddt_mytest, 'test_hello_2_2')


def test_ddt_data_doc_attribute():
    """
    Test the ``__doc__`` attribute handling of ``data`` items with ``ddt``
    """

    def func_w_doc():
        """testFunctionDocstring {6}

        :param: None
        :return: None
        """
        pass

    def func_wo_doc():
        pass

    class Myint(int):
        pass

    class Mytest(object):
        pass

    d1 = Myint(1)
    d1.__name__ = 'case1'
    d1.__doc__ = """docstring1"""

    d2 = Myint(2)
    d2.__name__ = 'case2'

    data_hello = data(d1, d2, {'test': True})(func_w_doc)
    data_hello2 = data(d1, d2, {'test': True})(func_wo_doc)

    setattr(Mytest, 'first_test', data_hello)
    setattr(Mytest, 'second_test', data_hello2)
    ddt_mytest = ddt(Mytest)

    assert getattr(
        getattr(ddt_mytest, 'first_test_1_case1'), '__doc__'
    ) == d1.__doc__
    assert getattr(
        getattr(ddt_mytest, 'first_test_2_case2'), '__doc__'
    ) == func_w_doc.__doc__
    assert getattr(
        getattr(ddt_mytest, 'first_test_3'), '__doc__'
    ) == func_w_doc.__doc__
    assert getattr(
        getattr(ddt_mytest, 'second_test_1_case1'), '__doc__'
    ) == d1.__doc__
    assert getattr(
        getattr(ddt_mytest, 'second_test_2_case2'), '__doc__'
    ) is None
    assert getattr(getattr(ddt_mytest, 'second_test_3'), '__doc__') is None


@pytest.mark.skipif(sys.version_info.major > 2, reason='Python2 only test')
def test_ddt_data_unicode_py2():
    """
    Test that unicode strings are converted to function names correctly
    """
    @ddt
    class Mytest(object):
        @data(u'ascii', u'non-ascii-\N{SNOWMAN}', {u'\N{SNOWMAN}': 'data'})
        def test_hello(self, val):
            pass

    assert getattr(Mytest, 'test_hello_1_ascii') is not None
    assert getattr(Mytest, 'test_hello_2_non_ascii__u2603') is not None
    assert getattr(Mytest, 'test_hello_3') is not None


@pytest.mark.skipif(sys.version_info.major < 3, reason='Python3 only test')
def test_ddt_data_unicode_py3():
    """
    Test that unicode strings are converted to function names correctly
    """
    @ddt
    class Mytest(object):
        @data('ascii', 'non-ascii-\N{SNOWMAN}', {'\N{SNOWMAN}': 'data'})
        def test_hello(self, val):
            pass

    assert getattr(Mytest, 'test_hello_1_ascii') is not None
    assert getattr(Mytest, 'test_hello_2_non_ascii__') is not None
    assert getattr(Mytest, 'test_hello_3') is not None


def test_ddt_data_object():
    """
    Test not using value if non-trivial arguments
    """

    @ddt
    class Mytest(object):
        @data(object())
        def test_object(self, val):
            pass
    assert getattr(Mytest, 'test_object_1') is not None


def test_feed_data_with_invalid_identifier():
    """
    Test that data is fed to the decorated tests
    """
    tests = list(filter(_is_test, DummyInvalidIdentifier.__dict__))
    assert len(tests) == 1

    obj = DummyInvalidIdentifier()
    method = getattr(obj, tests[0])
    assert (
        method.__name__ ==
        'test_data_with_invalid_identifier_1_32v2_g__Gmw845h_W_b53wi_'
    )
    assert method() == '32v2 g #Gmw845h$W b53wi.'


@mock.patch('ddt._have_yaml', False)
def test_load_yaml_without_yaml_support():
    """
    Test that YAML files are not loaded if YAML is not installed.
    """

    @ddt
    class NoYAMLInstalledTest(object):

        @file_data('data/test_data_dict.yaml')
        def test_file_data_yaml_dict(self, value):
            assert has_three_elements(value)

    tests = filter(_is_test, NoYAMLInstalledTest.__dict__)

    obj = NoYAMLInstalledTest()
    for test in tests:
        method = getattr(obj, test)
        with pytest.raises(ValueError):
            method()


def test_load_yaml_with_python_tag():
    """
    Test that YAML files containing python tags throw no exception if an
    loader allowing python tags is passed.
    """

    from yaml import UnsafeLoader
    from yaml.constructor import ConstructorError

    def str_to_type(class_name):
        return getattr(modules[__name__], class_name)

    try:
        @ddt
        class YamlDefaultLoaderTest(object):
            @file_data('data/test_functional_custom_tags.yaml')
            def test_cls_is_instance(self, cls, expected):
                assert isinstance(cls, str_to_type(expected))
    except Exception as e:
        if not isinstance(e, ConstructorError):
            raise AssertionError()

    @ddt
    class YamlUnsafeLoaderTest(object):
        @file_data('data/test_functional_custom_tags.yaml', UnsafeLoader)
        def test_cls_is_instance(self, instance, expected):
            assert isinstance(instance, str_to_type(expected))

    tests = list(filter(_is_test, YamlUnsafeLoaderTest.__dict__))
    obj = YamlUnsafeLoaderTest()

    if not tests:
        raise AssertionError('No tests have been found.')

    for test in tests:
        method = getattr(obj, test)
        method()
