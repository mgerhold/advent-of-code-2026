use anyhow::anyhow;
use std::collections::HashMap;
use std::fs::read_to_string;
use strum::{EnumIter, IntoEnumIterator};

const WAYPOINTS: &[u8] = b"roygbvroygbv";

#[derive(Debug, Clone, Copy, Eq, PartialEq, Hash, EnumIter)]
#[repr(u8)]
enum Color {
    Red,
    Orange,
    Yellow,
    Green,
    Blue,
    Violet,
}

#[derive(Debug, thiserror::Error)]
#[error("{value} does not represent a valid Color")]
struct ColorConversionError {
    value: u8,
}

impl TryFrom<u8> for Color {
    type Error = ColorConversionError;

    fn try_from(value: u8) -> Result<Self, Self::Error> {
        match value {
            b'r' => Ok(Self::Red),
            b'o' => Ok(Self::Orange),
            b'y' => Ok(Self::Yellow),
            b'g' => Ok(Self::Green),
            b'b' => Ok(Self::Blue),
            b'v' => Ok(Self::Violet),
            _ => Err(ColorConversionError { value }),
        }
    }
}

#[derive(Debug, Clone, Copy, Eq, PartialEq, Hash)]
struct Step {
    from: Color,
    to: Color,
}

fn main() -> anyhow::Result<()> {
    let mut distances_by_step = HashMap::new();
    for from in Color::iter() {
        for to in Color::iter() {
            let step = Step { from, to };
            let from_index = WAYPOINTS
                .iter()
                .filter_map(|char| Color::try_from(*char).ok())
                .position(|color| color == from)
                .ok_or(anyhow!("color not found int waypoints"))?;
            let to_skip = from_index + 1;
            let to_index = WAYPOINTS
                .iter()
                .skip(to_skip)
                .filter_map(|char| Color::try_from(*char).ok())
                .position(|color| color == to)
                .ok_or(anyhow!("color not found int waypoints"))?
                + to_skip;
            println!("{step:?}: {from_index}, {to_index}");
            let distance = to_index - from_index;
            distances_by_step.insert(step, distance);
        }
    }
    for program in read_to_string("input.txt")?
        .lines()
        .filter(|line| !line.is_empty())
    {
        print!("{program}: ");
        let mut robot_position = Color::iter().next().unwrap();
        let mut sum = 0;
        for char in program.as_bytes() {
            let to = Color::try_from(*char)?;
            let step = Step {
                from: robot_position,
                to,
            };
            sum += distances_by_step
                .get(&step)
                .ok_or(anyhow!("hashmap lookup failed"))?;
            robot_position = to;
        }
        println!("{sum}");
    }

    let get_distance = |step| distances_by_step.get(&step).unwrap();
    for program in read_to_string("input.txt")?
        .lines()
        .filter(|line| !line.is_empty())
    {
        print!("{program}: ");
        let mut colors_by_count = HashMap::<_, usize>::new();
        for char in program.as_bytes() {
            let color = Color::try_from(*char)?;
            *colors_by_count.entry(color).or_default() += 1;
        }
        let mut sum = 0;
        let mut robot_position = Color::iter().next().unwrap();
        while colors_by_count.values().sum::<usize>() > 0 {
            let mut best_step = None;
            for possible_target in Color::iter().filter(|color| match colors_by_count.get(color) {
                Some(count) => *count > 0,
                None => false,
            }) {
                let possible_step = Step {
                    from: robot_position,
                    to: possible_target,
                };
                if best_step.is_none_or(|previously_best_step| {
                    get_distance(possible_step) > get_distance(previously_best_step)
                }) {
                    best_step = Some(possible_step);
                }
            }
            *colors_by_count.get_mut(&best_step.unwrap().to).unwrap() -= 1;
            let max_distance = get_distance(best_step.unwrap());
            robot_position = best_step.unwrap().to;
            sum += max_distance;
        }
        println!("{sum}");
    }
    Ok(())
}
