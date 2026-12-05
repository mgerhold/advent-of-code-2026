use std::collections::HashSet;

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
enum RunMode {
    Example,
    RealInput,
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
enum Part {
    Part1,
    Part2,
}

const RUN_MODE: RunMode = RunMode::RealInput;
const PART: Part = Part::Part2;

#[derive(Debug, Clone, Copy)]
enum Button {
    Append(u64),
    Multiply(u64),
    Divide(u64),
    Replace { what: u64, substitute: u64 },
    Octal,
    Backspace,
}

#[derive(Debug, Clone, Copy)]
struct FancyMicrowave<'a> {
    buttons: &'a [Button],
    display_value: u64,
}

impl<'a> FancyMicrowave<'a> {
    fn new(buttons: &'a [Button]) -> Self {
        Self {
            buttons,
            display_value: 0,
        }
    }

    fn press(self, button: &Button) -> Self {
        let new_display_value = match button {
            Button::Append(value) => self.display_value * 10 + value,
            Button::Multiply(value) => self.display_value * value,
            Button::Divide(value) => self.display_value / value,
            Button::Replace { what, substitute } => {
                Self::replace_digit(self.display_value, *what, *substitute)
            }
            Button::Octal => Self::to_octal(self.display_value),
            Button::Backspace => self.display_value / 10,
        };
        Self {
            buttons: self.buttons,
            display_value: new_display_value,
        }
    }

    fn replace_digit(mut value: u64, what: u64, substitute: u64) -> u64 {
        const MAX_POW10: u64 = 10_u64.pow(u64::MAX.ilog10());
        let mut is_leading_zero = true;
        let mut power = MAX_POW10;
        let mut result = 0;
        while power > 0 {
            let digit = value / power % 10;
            if digit != 0 {
                is_leading_zero = false;
            }
            let digit = if !is_leading_zero && digit == what {
                substitute
            } else {
                digit
            };
            result = result * 10 + digit;
            power /= 10;
        }
        result
    }

    fn to_octal(value: u64) -> u64 {
        (0..=63).rev().step_by(3).fold(0_u64, |accumulator, shift| {
            accumulator * 10 + ((value >> shift) & 0b111)
        })
    }
}

fn explore_possibilities(
    microwave: FancyMicrowave<'_>,
    explored: &mut HashSet<u64>,
    seen_display_values: &mut HashSet<u64>,
    num_steps_remaining: usize,
) {
    if !seen_display_values.insert(microwave.display_value) {
        return;
    }
    if PART == Part::Part2 && microwave.display_value > 9999 {
        return;
    }
    explored.insert(microwave.display_value);
    if num_steps_remaining == 0 {
        return;
    }
    for button in microwave.buttons {
        let new_microwave = microwave.press(button);
        explore_possibilities(
            new_microwave,
            explored,
            seen_display_values,
            num_steps_remaining - 1,
        );
    }
}

fn main() {
    let microwave = match RUN_MODE {
        RunMode::Example => &[
            Button::Append(9),
            Button::Multiply(9),
            Button::Divide(2),
            Button::Replace {
                what: 1,
                substitute: 9,
            },
            Button::Octal,
            Button::Backspace,
        ][..],
        RunMode::RealInput => &[
            Button::Octal,
            Button::Multiply(7),
            Button::Append(4),
            Button::Replace {
                what: 0,
                substitute: 3,
            },
            Button::Append(9),
            Button::Multiply(6),
            Button::Replace {
                what: 1,
                substitute: 9,
            },
            Button::Divide(3),
            Button::Backspace,
        ][..],
    };
    let microwave = FancyMicrowave::new(microwave);
    let mut possibilities = HashSet::new();
    let num_steps = match PART {
        Part::Part1 => 3,
        Part::Part2 => usize::MAX,
    };
    let mut seen_display_values = HashSet::new();
    explore_possibilities(
        microwave,
        &mut possibilities,
        &mut seen_display_values,
        num_steps,
    );
    let solution = possibilities.iter().sum::<u64>();
    println!("{solution}");
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn octal_conversion_yields_correct_results() {
        let test_cases: &[(u64, u64)] = &[
            (0, 0),
            (1, 1),
            (7, 7),
            (8, 10),
            (992451240, 7311715250),
            (4061274963, 36204421523),
            (3099263859, 27056601563),
            (247041824, 1656307440),
            (3792261915, 34202251433),
            (2006145602, 16744655102),
            (818666074, 6062755132),
            (389458373, 2715524705),
            (2975722062, 26127365116),
            (798830653, 5747230075),
            (1016321138, 7444752162),
            (3017601561, 26367171031),
            (365887444, 2563577724),
            (373153924, 2617360204),
            (3214093878, 27744627066),
            (4047066735, 36116253157),
            (3703566779, 33457770673),
            (2685367146, 24003671552),
            (745101094, 5432253446),
            (523269260, 3714072214),
        ];
        for (decimal, octal) in test_cases {
            assert_eq!(FancyMicrowave::to_octal(*decimal), *octal);
        }
    }

    #[test]
    fn replace_function_yields_correct_result() {
        let test_cases: &[(u64, u64, u64, u64)] = &[
            (1242246169, 3, 7, 1242246169),
            (2008167084, 2, 3, 3008167084),
            (1918001660, 3, 5, 1918001660),
            (1443354826, 2, 2, 1443354826),
            (156548592, 0, 2, 156548592),
            (3399929294, 0, 6, 3399929294),
            (1508970159, 1, 2, 2508970259),
            (1915019247, 7, 3, 1915019243),
            (2427306361, 1, 6, 2427306366),
            (2255888138, 6, 6, 2255888138),
            (1366619603, 6, 5, 1355519503),
            (2549705351, 3, 5, 2549705551),
            (167165614, 6, 8, 187185814),
            (1050861688, 4, 2, 1050861688),
            (4129547665, 6, 5, 4129547555),
            (2088644891, 5, 5, 2088644891),
            (1797668880, 5, 4, 1797668880),
            (357332683, 6, 0, 357332083),
            (1760296274, 8, 3, 1760296274),
            (1473580634, 5, 3, 1473380634),
        ];
        for (input, what, substitute, expected_result) in test_cases {
            assert_eq!(
                FancyMicrowave::replace_digit(*input, *what, *substitute),
                *expected_result
            );
        }
    }
}
