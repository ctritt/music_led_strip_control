const categoryAnchors = {
    special: '#effect_list .pcoded-menu-caption:contains("Special Effects")',
    non_music: '#effect_list .pcoded-menu-caption:contains("Non-Music Effects")',
    music: '#effect_list .pcoded-menu-caption:contains("Music Effects")'
};

$(() => {
    if (!$('#effect_list').length) {
        return;
    }

    $.ajax('/api/resources/effects').done((effects) => {
        const customEffects = effects.custom || {};
        Object.entries(customEffects).forEach(([effectId, effect]) => {
            if ($(`#effect_list a[href="/effects/${effectId}"]`).length) {
                return;
            }

            const item = $(`<li><a href="/effects/${effectId}">${effect.name}</a></li>`);
            const caption = $(categoryAnchors[effect.category] || categoryAnchors.non_music).closest('li');
            if (caption.length) {
                caption.after(item);
            } else {
                $('#effect_list').append(item);
            }
        });
    });
});
