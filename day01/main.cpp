#include <algorithm>
#include <array>
#include <cctype>
#include <cstdlib>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <optional>
#include <ranges>
#include <string>
#include <string_view>
#include <unordered_map>
#include <vector>

using namespace std::string_view_literals;

using u64 = std::uint64_t;
using Greater = std::greater<u64>;
using Less = std::less<u64>;

[[nodiscard]] static auto load_text_from_file(std::filesystem::path const& path) -> std::string {
    auto file = std::ifstream{ path };
    if (not file) {
        std::cerr << "Failed to read from file.\n";
        std::exit(EXIT_FAILURE);
    }
    auto stream = std::ostringstream{};
    stream << file.rdbuf();
    return std::move(stream).str();
}

[[nodiscard]] static auto trim(std::string_view view) -> std::string_view {
    static constexpr auto is_not_whitespace = [](auto const c) {
        return not std::isspace(static_cast<unsigned char>(c));
    };
    auto const left_iterator = std::ranges::find_if(view, is_not_whitespace);
    auto const right_iterator = std::ranges::find_if(std::views::reverse(view), is_not_whitespace);
    return std::string_view{ left_iterator, right_iterator.base() };
}

template<typename T>
concept U64Comparator = std::same_as<decltype(std::declval<T>()(u64{}, u64{})), bool>;

static auto print_solution(std::filesystem::path const& path, U64Comparator auto const comparator) {
    auto const text = load_text_from_file(path);
    auto lines = std::vector<std::string_view>{};
    auto counts_by_value = std::unordered_map<u64, u64>{};
    for (auto const& line :
         std::views::split(std::string_view{ text }, "\n"sv) | std::views::transform([](auto const& view) {
             return trim(std::string_view{ view });
         }) | std::views::filter([](auto const view) { return not view.empty(); })) {
        auto value = decltype(counts_by_value)::key_type{ 0 };
        if (not std::from_chars(line.data(), line.data() + line.length(), value)) {
            std::cerr << "Failed to convert line to number.\n";
            std::exit(EXIT_FAILURE);
        }
        if (auto const [insert_iterator, did_insert] = counts_by_value.emplace(std::pair{ value, 1 }); not did_insert) {
            ++insert_iterator->second;
        }
    }

    static constexpr auto n = 3uz;

    auto top_n = std::array<std::optional<decltype(counts_by_value)::const_iterator>, n>{};
    top_n.fill(std::nullopt);

    for (auto it = counts_by_value.cbegin(); it != counts_by_value.cend(); ++it) {
        auto const array_iterator = std::ranges::find_if(top_n, [&it, comparator](auto const& slot) {
            auto const& [value, count] = *it;
            return not slot.has_value() or comparator(count, slot.value()->second);
        });
        if (array_iterator == top_n.cend()) {
            continue;
        }
        auto const index = static_cast<std::size_t>(array_iterator - top_n.cbegin());
        auto const num_elements_to_copy = top_n.size() - index - 1;
        for (auto element_index = 0uz; element_index < num_elements_to_copy; ++element_index) {
            top_n.at(top_n.size() - element_index - 1) = top_n.at(top_n.size() - element_index - 2);
        }
        *array_iterator = it;
    }

    for (auto const& it : top_n) {
        if (it.has_value()) {
            auto const& [value, count] = *it.value();
            std::cout << "value: " << value << ", " << count << " times\n";
        }
    }

    auto const sum = std::ranges::fold_left(
            top_n | std::views::filter([](auto const& it) { return it.has_value(); })
                    | std::views::transform([](auto const& it) { return it.value()->first; }),
            u64{ 1 },
            [](auto const accumulator, auto const current) { return accumulator * current; }
    );
    std::cout << "Result: " << sum << '\n';
}

template<typename... Ts>
static auto print_solutions(std::filesystem::path const& path) {
    auto index = 1uz;
    (
            [&] {
                std::cout << "Part " << index << "\n";
                print_solution(path, Ts{});
                ++index;
            }(),
            ...);
}

auto main() -> int {
    print_solutions<Greater, Less>("example.txt");
}
