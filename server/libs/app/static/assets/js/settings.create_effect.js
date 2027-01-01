import { Device } from './classes/Device.js';
import Toast from './classes/Toast.js';

const categoryLabels = {
    special: 'Special Effect',
    non_music: 'Non-Music',
    music: 'Music'
};

let generatedVariations = [];
let currentDeviceId = 'all_devices';

$(() => {
    $('.navbar-content').trigger('mouseover');
    $('#effect_list').slideDown();

    if (!jinja_devices.length) {
        new Toast('No devices found. Create a new device in "Device Settings".', true).info();
        $('#generate_variations_btn').prop('disabled', true);
        return;
    }

    const devicesById = jinja_devices.reduce((obj, device) => {
        obj[device.id] = device.name;
        return obj;
    }, {});
    const baseGroup = new Device({ assigned_to: devicesById, id: 'all_devices', name: 'All Devices' });
    const devices = jinja_devices.map(d => new Device(d));
    const groups = [baseGroup, ...jinja_groups.map(g => new Device(g))];

    const syncCurrentDevice = () => {
        const current = [...devices, ...groups].find(item => item.isCurrent);
        currentDeviceId = current ? current.id : 'all_devices';
    };
    syncCurrentDevice();

    [...devices, ...groups].forEach(item => {
        $(item.link).on('click', () => {
            currentDeviceId = item.id;
        });
    });

    $('#generate_variations_btn').on('click', () => {
        generateVariations();
    });

    $('#variation_list').on('click', '.demo_variation_btn', (event) => {
        const index = Number($(event.currentTarget).closest('.variation_card').attr('data-index'));
        demoVariation(generatedVariations[index]);
    });

    $('#variation_list').on('click', '.add_variation_btn', (event) => {
        const index = Number($(event.currentTarget).closest('.variation_card').attr('data-index'));
        addVariation(generatedVariations[index]);
    });
});

const selectedCategory = () => $('input[name="effect_category"]:checked').val();

const generateVariations = () => {
    const description = $('#effect_description').val().trim();
    const category = selectedCategory();

    if (!description) {
        new Toast('Enter a description for the effect.').error();
        return;
    }

    const button = $('#generate_variations_btn');
    button.prop('disabled', true).text('Creating Variations...');

    $.ajax({
        url: '/api/effects/custom/generate',
        type: 'POST',
        data: JSON.stringify({ description, category }),
        contentType: 'application/json;charset=UTF-8',
        timeout: 120000
    }).done((response) => {
        generatedVariations = (response.variations || []).map((variation) => ({
            ...variation,
            description,
            category
        }));
        renderVariations(response);
        new Toast('Three variations are ready to demo.').success();
    }).fail((data) => {
        console.log(data.responseText);
        new Toast('Could not create effect variations.').error();
    }).always(() => {
        button.prop('disabled', false).text('Create Variations');
    });
};

const renderVariations = (response) => {
    const modelLabel = response.model ? ` (${response.model})` : '';
    const usedGrok = response.source === 'grok' || (response.model || '').startsWith('grok');
    const sourceText = {
        grok: `Created with Grok${modelLabel}.`,
        local_ai: `Created with local AI${modelLabel}.`,
        mixed: `Created with ${usedGrok ? 'Grok' : 'local AI'}${modelLabel}, with extra local variations to complete the set.`,
        local_generator: 'AI did not return usable variations, so three local variations were created from the description.'
    };

    $('#variation_source').text(sourceText[response.source] || sourceText.local_generator);
    $('#variation_list').empty();

    generatedVariations.forEach((variation, index) => {
        const swatches = variation.colors.map((color) => (
            `<span class="custom_effect_swatch" style="background: rgb(${color[0]}, ${color[1]}, ${color[2]});"></span>`
        )).join('');

        $('#variation_list').append(`
            <div class="col-md-4 mb-3">
                <div class="card variation_card h-100" data-index="${index}">
                    <div class="card-block">
                        <h5>${variation.name}</h5>
                        <p>${variation.summary}</p>
                        <p class="text-muted mb-2">${categoryLabels[variation.category]} · ${variation.pattern.replaceAll('_', ' ')}</p>
                        <div class="custom_effect_swatches mb-3">${swatches}</div>
                        <button type="button" class="btn btn-primary btn-sm demo_variation_btn mr-2">Demo</button>
                        <button type="button" class="btn btn-success btn-sm add_variation_btn">Add as New Effect</button>
                    </div>
                </div>
            </div>
        `);
    });

    $('#variation_results').removeClass('d-none');
};

const demoVariation = (variation) => {
    $.ajax({
        url: '/api/effects/custom/demo',
        type: 'POST',
        data: JSON.stringify({ device: currentDeviceId, variation }),
        contentType: 'application/json;charset=UTF-8'
    }).done(() => {
        new Toast(`Demoing ${variation.name}.`).success();
    }).fail((data) => {
        console.log(data.responseText);
        new Toast('Could not demo this variation.').error();
    });
};

const addVariation = (variation) => {
    $.ajax({
        url: '/api/effects/custom',
        type: 'POST',
        data: JSON.stringify({ device: currentDeviceId, variation }),
        contentType: 'application/json;charset=UTF-8'
    }).done((response) => {
        new Toast(`${response.name} was added as a new effect.`).success();
        window.setTimeout(() => {
            window.location.href = `/effects/${response.effect}`;
        }, 700);
    }).fail((data) => {
        console.log(data.responseText);
        new Toast('Could not add this effect.').error();
    });
};
