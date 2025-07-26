import pandas as pd
from flask import Flask, request, jsonify, render_template

app = Flask(__name__)
app.json.sort_keys = False


class Filepath:
    ACTIVITY_LEVELS: str = 'activity_levels.json'


class Data:
    ACTIVITY_LEVELS: pd.DataFrame = pd.read_json(Filepath.ACTIVITY_LEVELS, dtype=dict(
        short_label=str, label=str, adjustment=float))


class Unit:
    LB: str = 'lb'
    IN: str = 'in'


class UnitConvMultiplier:
    LB_TO_KG: float = 0.453592
    IN_TO_CM: float = 2.54


class Sex:
    F: str = 'F'
    M: str = 'M'


class SexAdjustment:
    F: int = -161
    M: int = 5


def calculate_bmr_and_tdee(**kwargs) -> tuple[int, int]:
    weight: float = kwargs.get('weight')
    weight_unit: str = kwargs.get('weight_unit')
    height: float = kwargs.get('height')
    height_unit: str = kwargs.get('height_unit')
    age: float = kwargs.get('age')
    sex: str = kwargs.get('sex')
    activity_level: str = kwargs.get('activity_level')
    sex_adjustment: int = 0

    # get activity adjustment from activity level input
    try:
        activity_adjustment: float = Data.ACTIVITY_LEVELS[Data.ACTIVITY_LEVELS.label == activity_level].iloc[
            0].adjustment
    except IndexError:
        activity_adjustment: float = Data.ACTIVITY_LEVELS[Data.ACTIVITY_LEVELS.short_label == activity_level].iloc[
            0].adjustment

    if weight_unit == Unit.LB:
        weight *= UnitConvMultiplier.LB_TO_KG
    if height_unit == Unit.IN:
        height *= UnitConvMultiplier.IN_TO_CM

    if sex and sex.upper() == Sex.F:
        sex_adjustment = SexAdjustment.F
    elif sex and sex.upper() == Sex.M:
        sex_adjustment = SexAdjustment.M

    bmr = (10 * weight) + (6.25 * height) - (5 * age) + sex_adjustment
    tdee = bmr * activity_adjustment
    return int(round(bmr)), int(round(tdee))


def change_weight(**kwargs) -> dict[str, float]:
    weight_change: float = kwargs.get('weight_change')
    if weight_change:
        kwargs['weight'] += weight_change
    return kwargs


def change_height(**kwargs) -> dict[str, float]:
    height_change: float = kwargs.get('height_change')
    if height_change:
        kwargs['height'] += height_change
    return kwargs


def change_age(**kwargs) -> dict[str, float]:
    age_change: float = kwargs.get('age_change')
    if age_change:
        kwargs['age'] += age_change
    return kwargs


def change_sex(**kwargs) -> dict[str, float]:
    kwargs['sex'] = {Sex.F: Sex.M, Sex.M: Sex.F}.get(kwargs['sex'].upper())
    return kwargs


def change_activity_level(**kwargs) -> dict[str, float]:
    changed_activity_level: str = kwargs.get('changed_activity_level')
    if changed_activity_level:
        kwargs['activity_level'] = changed_activity_level
    return kwargs


@app.route('/', methods=['GET', 'POST'])
def index():
    if request.method == 'GET':
        return render_template('index.html', activity_levels=Data.ACTIVITY_LEVELS.label.to_list())

    payload = request.json
    weight = payload.get('weight')
    weight_unit = payload.get('weight_unit')
    height = payload.get('height')
    height_unit = payload.get('height_unit')
    age = payload.get('age')
    sex = payload.get('sex')
    activityLevel = payload.get('activityLevel')

    result = []
    if not weight:
        result.append({'Error(s)': 'Enter weight.'})
    if not height:
        result.append({'Error(s)': 'Enter height.'})
    if not age:
        result.append({'Error(s)': 'Enter age.'})
    if result:
        return result

    params = dict(
        weight=float(weight),
        weight_unit=weight_unit,
        height=float(height),
        height_unit=height_unit,
        age=float(age),
        sex=sex,
        activity_level=activityLevel,
    )
    scenarios_with_modified_params = {
        'As entered': params,
        'After 10 lb loss': change_weight(**params, weight_change=-10),
        'After 20 lb loss': change_weight(**params, weight_change=-20),
        'After 10 lb gain': change_weight(**params, weight_change=10),
        'After 20 lb gain': change_weight(**params, weight_change=20),
        'If 6 in taller': change_height(**params, height_change=6),
        'If 6 in shorter': change_height(**params, height_change=-6),
        'If 10y younger': change_age(**params, age_change=-10),
        'If 10y older': change_age(**params, age_change=10),
        'If other sex': change_sex(**params),
    }

    actual_bmr, actual_tdee = calculate_bmr_and_tdee(**params)
    for scenario_label, modified_params in scenarios_with_modified_params.items():
        scenario_bmr, scenario_tdee = calculate_bmr_and_tdee(**modified_params)
        result.extend([{
            'Scenario': scenario_label,
            'BMR': scenario_bmr,
            'TDEE': scenario_tdee,
            'ΔTDEE': scenario_tdee - actual_tdee,
        }])

    return jsonify(result)


if __name__ == '__main__':
    app.run(debug=True)
