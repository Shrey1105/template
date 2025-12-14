<#import "template.ftl" as layout>
<@layout.registrationLayout displayMessage=false; section>

    <#if section = "header">
        Something went wrong
    </#if>

    <#if section = "form">
        <div class="sv-alert sv-alert-error">
            ${kcSanitize(message.summary)?no_esc}
        </div>
        
        <#if skipLink??>
        <#else>
            <#if client?? && client.baseUrl?has_content>
                <a href="${client.baseUrl}" class="sv-button" style="display: block; text-align: center; text-decoration: none;">
                    Back to Application
                </a>
            </#if>
        </#if>
    </#if>

</@layout.registrationLayout>
