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

const RUN_MODE: RunMode = RunMode::Example;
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

    fn replace_digit(value: u64, what: u64, substitute: u64) -> u64 {
        let mut string = value.to_string();
        let what = b'0' + u8::try_from(what).unwrap();
        let substitute = b'0' + u8::try_from(substitute).unwrap();
        unsafe {
            let string = string.as_bytes_mut();
            assert!(what <= 127);
            assert!(substitute <= 127);
            for char in string {
                if *char == what {
                    *char = substitute;
                }
            }
        }
        str::parse::<u64>(&string).unwrap()
    }

    fn to_octal(value: u64) -> u64 {
        str::parse::<u64>(&format!("{value:o}")).unwrap()
    }
}

fn explore_possibilities(
    microwave: FancyMicrowave<'_>,
    explored: &mut HashSet<u64>,
    seen_display_values: &mut HashSet<u64>,
    num_steps_remaining: usize,
) {
    if seen_display_values.contains(&microwave.display_value) {
        return;
    }
    seen_display_values.insert(microwave.display_value);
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
    let mut possibilities = possibilities.into_iter().collect::<Vec<_>>();
    possibilities.sort();
    for possibility in &possibilities {
        println!("{possibility}");
    }
    let part1_solution = possibilities.iter().sum::<u64>();
    println!("{part1_solution}");
}
