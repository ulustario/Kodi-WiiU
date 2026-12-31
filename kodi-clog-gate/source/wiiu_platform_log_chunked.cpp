/* Implementazione nativa dell'interfaccia IPlatformLog di Kodi per Wii U. */
#include "utils/IPlatformLog.h"
#include <coreinit/debug.h>
#include <spdlog/sinks/base_sink.h>
#include <spdlog/sinks/dist_sink.h>
#include <fmt/format.h>
#include <algorithm>
#include <memory>
#include <mutex>
#include <string>
#include <vector>

namespace {
// OSReport su Cemu ha troncato una riga di 1200 byte a 270 byte.
// Limite conservativo del payload, lasciando margine per il prefisso aggiunto.
constexpr size_t MaxPayload=192;
bool utf8_continuation(char c)
{
    return (static_cast<unsigned char>(c)&0xc0)==0x80;
}
void emit_line(const std::string& line,bool newline)
{
    if(line.size()<=MaxPayload) {
        OSReport("%s%s",line.c_str(),newline?"\n":"");
        return;
    }
    std::vector<std::string> parts;
    for(size_t begin=0;begin<line.size();) {
        size_t end=std::min(begin+MaxPayload,line.size());
        // Non separare i byte di una sequenza UTF-8 valida.
        while(end<line.size()&&end>begin&&utf8_continuation(line[end]))--end;
        if(end==begin)end=std::min(begin+MaxPayload,line.size());
        parts.emplace_back(line.substr(begin,end-begin));
        begin=end;
    }
    // Ogni pezzo è emesso davvero da OSReport con ordine esplicito, non
    // silenziato o sostituito dall'observer. Il payload non è formato printf.
    for(size_t i=0;i<parts.size();++i)
        OSReport("[WIIU_LOG_CHUNK %u/%u] %s\n",static_cast<unsigned>(i+1),
                 static_cast<unsigned>(parts.size()),parts[i].c_str());
}
void emit_text(const std::string& text)
{
    if(text.size()<=MaxPayload) {
        // Mantiene identico il comportamento precedente per messaggi corti.
        OSReport("%s",text.c_str());
        return;
    }
    for(size_t begin=0;begin<text.size();) {
        size_t end=text.find('\n',begin);
        const bool newline=end!=std::string::npos;
        if(!newline)end=text.size();
        emit_line(text.substr(begin,end-begin),newline);
        begin=newline?end+1:end;
    }
}
class WiiUConsoleSink final : public spdlog::sinks::base_sink<std::mutex>
{
protected:
    void sink_it_(const spdlog::details::log_msg& message) override
    {
        spdlog::memory_buf_t formatted;
        formatter_->format(message,formatted);
        const std::string text=fmt::to_string(formatted);
        // Il formato è costante: caratteri '%' nel messaggio non sono formati.
        emit_text(text);
    }
    void flush_() override
    {
        // OSReport è l'uscita diagnostica sincrona: nessun file del sink da svuotare.
    }
};
class WiiUPlatformLog final : public IPlatformLog
{
public:
    spdlog_filename_t GetLogFilename(const std::string& filename) const override
    {
        return filename;
    }
    void AddSinks(std::shared_ptr<spdlog::sinks::dist_sink<std::mutex>> distributionSink) const override
    {
        distributionSink->add_sink(std::make_shared<WiiUConsoleSink>());
    }
};
}
std::unique_ptr<IPlatformLog> IPlatformLog::CreatePlatformLog()
{
    return std::make_unique<WiiUPlatformLog>();
}
